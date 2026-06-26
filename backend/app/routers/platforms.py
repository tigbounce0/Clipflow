"""
Platform integration stubs for TikTok, Instagram, and Facebook.
These simulate the connection/import flow until real API integration is built.
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
import uuid
from datetime import datetime

from app.database import get_db
from app.models import Video, VideoStatus
from app.schemas import PlatformImportRequest, PlatformImportResponse

router = APIRouter()

# Simulated webhook endpoints for each platform
PLATFORM_WEBHOOKS = {
    "tiktok": "/api/webhooks/tiktok",
    "instagram": "/api/webhooks/instagram",
    "facebook": "/api/webhooks/facebook",
}


@router.post("/import", response_model=PlatformImportResponse)
async def import_from_platform(
    req: PlatformImportRequest,
    db: Session = Depends(get_db),
):
    """
    Import a live stream from a social platform by URL.

    This creates a placeholder video record and queues it for download.
    Actual stream download will be implemented in a future phase.
    """
    if req.platform not in PLATFORM_WEBHOOKS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported platform '{req.platform}'. Supported: {', '.join(PLATFORM_WEBHOOKS.keys())}",
        )

    # Create a placeholder video record
    stream_id = str(uuid.uuid4())[:8]
    video = Video(
        id=stream_id,
        original_filename=f"{req.platform}_live_{stream_id}.mp4",
        filename=f"{req.platform}_live_{stream_id}.mp4",
        file_path="",
        file_size_bytes=0,
        platform=req.platform,
        status=VideoStatus.QUEUED.value,
        source_url=req.source_url,
    )
    db.add(video)
    db.commit()
    db.refresh(video)

    return PlatformImportResponse(
        id=video.id,
        platform=req.platform,
        source_url=req.source_url,
        status=video.status,
        message=f"Stream from {req.platform} queued for import. Use GET /api/videos/{video.id} to check status.",
    )


@router.get("/webhooks/{platform}")
async def webhook_verification(platform: str):
    """
    Webhook verification endpoint (challenge response).
    Platforms send a verification request when setting up webhooks.
    """
    if platform not in PLATFORM_WEBHOOKS:
        raise HTTPException(status_code=404, detail="Unknown platform")
    return {
        "platform": platform,
        "webhook_url": PLATFORM_WEBHOOKS[platform],
        "status": "active",
        "message": f"Webhook endpoint for {platform} is active. Post live stream data here to auto-import.",
    }


@router.post("/webhooks/{platform}")
async def webhook_receive(platform: str, db: Session = Depends(get_db)):
    """
    Receive webhook payload from a platform when a live stream ends.

    Currently accepts any POST and creates a placeholder record.
    Full payload parsing will be implemented per platform.
    """
    if platform not in PLATFORM_WEBHOOKS:
        raise HTTPException(status_code=404, detail="Unknown platform")

    stream_id = str(uuid.uuid4())[:8]
    video = Video(
        id=stream_id,
        original_filename=f"{platform}_webhook_{stream_id}.mp4",
        filename=f"{platform}_webhook_{stream_id}.mp4",
        file_path="",
        file_size_bytes=0,
        platform=platform,
        status=VideoStatus.QUEUED.value,
        source_url=f"webhook:{platform}",
    )
    db.add(video)
    db.commit()
    db.refresh(video)

    return {
        "status": "received",
        "id": video.id,
        "platform": platform,
        "message": f"Webhook payload received from {platform}. Stream queued as {video.id}.",
    }


@router.get("/platforms")
async def list_platforms():
    """List supported platforms and their integration status."""
    return {
        "platforms": [
            {
                "name": "TikTok",
                "slug": "tiktok",
                "status": "stub",
                "webhook_url": PLATFORM_WEBHOOKS["tiktok"],
                "description": "Import TikTok live streams via URL or webhook.",
            },
            {
                "name": "Instagram",
                "slug": "instagram",
                "status": "stub",
                "webhook_url": PLATFORM_WEBHOOKS["instagram"],
                "description": "Import Instagram Live streams via URL or webhook.",
            },
            {
                "name": "Facebook",
                "slug": "facebook",
                "status": "stub",
                "webhook_url": PLATFORM_WEBHOOKS["facebook"],
                "description": "Import Facebook Live streams via URL or webhook.",
            },
        ]
    }