"""
Authentication API router: signup, login, profile management.
"""
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, EmailStr
from sqlalchemy.orm import Session

from app.database import get_db, init_db
from app.models import User
from app.auth import (
    hash_password,
    verify_password,
    create_access_token,
    get_current_user,
)

router = APIRouter()


class SignupRequest(BaseModel):
    email: str
    password: str
    display_name: str = ""


class LoginRequest(BaseModel):
    email: str
    password: str


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: dict


@router.on_event("startup")
async def startup():
    init_db()


@router.post("/auth/signup", response_model=AuthResponse)
async def signup(req: SignupRequest, db: Session = Depends(get_db)):
    """Create a new user account."""
    # Validate email format
    if "@" not in req.email or "." not in req.email:
        raise HTTPException(status_code=400, detail="Invalid email address")

    # Validate password strength
    if len(req.password) < 6:
        raise HTTPException(status_code=400, detail="Password must be at least 6 characters")

    # Check if email already exists
    existing = db.query(User).filter(User.email == req.email).first()
    if existing:
        raise HTTPException(status_code=409, detail="Email already registered")

    # Create user
    user = User(
        email=req.email,
        hashed_password=hash_password(req.password),
        display_name=req.display_name or req.email.split("@")[0],
        subscription_tier="free",
        subscription_status="active",
        minutes_limit=60,  # Free tier: 60 minutes/month
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    # Generate token
    token = create_access_token({"sub": user.id, "email": user.email})

    return AuthResponse(
        access_token=token,
        user=user.to_dict(),
    )


@router.post("/auth/login", response_model=AuthResponse)
async def login(req: LoginRequest, db: Session = Depends(get_db)):
    """Authenticate a user and return a JWT token."""
    user = db.query(User).filter(User.email == req.email).first()
    if not user or not verify_password(req.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid email or password")

    token = create_access_token({"sub": user.id, "email": user.email})

    return AuthResponse(
        access_token=token,
        user=user.to_dict(),
    )


@router.get("/auth/me")
async def get_profile(current_user: User = Depends(get_current_user)):
    """Get the current user's profile."""
    return current_user.to_dict()


@router.put("/auth/me")
async def update_profile(
    display_name: str = "",
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Update the current user's profile."""
    if display_name:
        current_user.display_name = display_name
        db.commit()
    return current_user.to_dict()


@router.get("/auth/users", response_model=list)
async def list_users(db: Session = Depends(get_db)):
    """List all users (admin)."""
    return [u.to_dict() for u in db.query(User).all()]