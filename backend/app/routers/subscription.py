"""
Subscription & Stripe integration router.
Handles tiered pricing plans and Stripe checkout/webhook flows.
"""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session
from typing import Optional
import stripe
import os

from app.database import get_db
from app.models import User, SubscriptionTier
from app.auth import get_current_user

router = APIRouter()

# Stripe config (set via env vars in production)
STRIPE_SECRET_KEY = os.environ.get("STRIPE_SECRET_KEY", "")
STRIPE_WEBHOOK_SECRET = os.environ.get("STRIPE_WEBHOOK_SECRET", "")

if STRIPE_SECRET_KEY:
    stripe.api_key = STRIPE_SECRET_KEY

# Plan definitions
PLANS = {
    "starter": {
        "name": "Starter",
        "price_monthly_usd": 9.99,
        "minutes_per_month": 300,  # 5 hours
        "features": ["300 minutes/month", "HD exports", "Remove watermark", "Basic support"],
    },
    "pro": {
        "name": "Pro",
        "price_monthly_usd": 24.99,
        "minutes_per_month": 1500,  # 25 hours
        "features": ["1500 minutes/month", "4K exports", "Remove watermark", "Priority support", "Batch processing"],
    },
    "unlimited": {
        "name": "Unlimited",
        "price_monthly_usd": 49.99,
        "minutes_per_month": 0,  # unlimited
        "features": ["Unlimited minutes", "4K exports", "Remove watermark", "24/7 support", "API access", "Team collaboration"],
    },
}


@router.get("/subscription/plans")
async def list_plans():
    """List available subscription plans with pricing."""
    return {
        "free": {
            "name": "Free",
            "price_monthly_usd": 0,
            "minutes_per_month": 60,
            "features": ["60 minutes/month", "SD exports", "Watermark on clips", "Community support"],
            "watermark": True,
        },
        **{k: {**v, "watermark": False} for k, v in PLANS.items()},
    }


@router.get("/subscription/my-plan")
async def get_my_plan(current_user: User = Depends(get_current_user)):
    """Get the current user's subscription details."""
    plan_info = {"free": {"minutes_per_month": 60, "watermark": True}, **PLANS}
    tier = current_user.subscription_tier or "free"
    info = plan_info.get(tier, plan_info["free"])

    return {
        "tier": tier,
        "status": current_user.subscription_status,
        "minutes_processed": current_user.minutes_processed,
        "minutes_limit": current_user.minutes_limit,
        "watermark_enabled": info.get("watermark", True),
        "plan_details": info,
    }


@router.post("/subscription/create-checkout")
async def create_checkout_session(
    plan: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Create a Stripe Checkout session for subscription upgrade."""
    if plan not in PLANS:
        raise HTTPException(status_code=400, detail=f"Invalid plan. Options: {', '.join(PLANS.keys())}")

    if not STRIPE_SECRET_KEY:
        # Demo mode: upgrade without Stripe
        current_user.subscription_tier = plan
        plan_info = PLANS[plan]
        current_user.minutes_limit = plan_info["minutes_per_month"]
        current_user.subscription_status = "active"
        db.commit()
        return {
            "status": "demo_upgrade",
            "tier": plan,
            "message": f"Upgraded to {plan_info['name']} (demo mode — no payment processed)",
        }

    # Real Stripe flow (requires STRIPE_SECRET_KEY env var)
    try:
        # Create or retrieve Stripe customer
        if not current_user.stripe_customer_id:
            customer = stripe.Customer.create(
                email=current_user.email,
                metadata={"user_id": current_user.id},
            )
            current_user.stripe_customer_id = customer.id
            db.commit()

        # Create checkout session
        checkout_session = stripe.checkout.Session.create(
            customer=current_user.stripe_customer_id,
            payment_method_types=["card"],
            line_items=[{
                "price_data": {
                    "currency": "usd",
                    "product_data": {"name": f"Cliplynne {PLANS[plan]['name']}"},
                    "unit_amount": int(PLANS[plan]["price_monthly_usd"] * 100),
                    "recurring": {"interval": "month"},
                },
                "quantity": 1,
            }],
            mode="subscription",
            success_url="http://localhost:5173/dashboard?upgrade=success",
            cancel_url="http://localhost:5173/pricing",
            metadata={"user_id": current_user.id, "plan": plan},
        )

        return {"checkout_url": checkout_session.url, "session_id": checkout_session.id}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Stripe error: {str(e)}")


@router.post("/subscription/webhook")
async def stripe_webhook(payload: dict):
    """Handle Stripe webhook events (subscription updates)."""
    # In production, verify webhook signature
    event_type = payload.get("type", "")
    data = payload.get("data", {}).get("object", {})

    if event_type == "checkout.session.completed":
        customer_id = data.get("customer")
        subscription_id = data.get("subscription")
        metadata = data.get("metadata", {})
        user_id = metadata.get("user_id")
        plan = metadata.get("plan")

        # Update user in a real DB session (simplified for demo)
        print(f"Webhook: User {user_id} subscribed to {plan}")

    return {"status": "received"}


@router.post("/subscription/cancel")
async def cancel_subscription(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Cancel the current user's subscription."""
    if current_user.subscription_tier == "free":
        raise HTTPException(status_code=400, detail="No active subscription to cancel")

    if current_user.stripe_subscription_id and STRIPE_SECRET_KEY:
        try:
            stripe.Subscription.delete(current_user.stripe_subscription_id)
        except Exception:
            pass  # Continue with downgrade even if Stripe fails

    current_user.subscription_tier = "free"
    current_user.subscription_status = "canceled"
    current_user.minutes_limit = 60
    current_user.stripe_subscription_id = None
    db.commit()

    return {
        "status": "canceled",
        "tier": "free",
        "message": "Subscription canceled. You've been moved to the Free tier.",
    }