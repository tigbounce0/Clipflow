from fastapi import APIRouter

router = APIRouter()

CLIPS_DB = [
    {
        "id": "clip-1",
        "title": "Epic Reaction Highlights",
        "duration": "0:45",
        "platform": "tiktok",
        "created_at": "2026-06-22",
        "status": "ready",
        "download_url": None,
    },
    {
        "id": "clip-2",
        "title": "Best Q&A Moments",
        "duration": "1:20",
        "platform": "instagram",
        "created_at": "2026-06-21",
        "status": "ready",
        "download_url": None,
    },
    {
        "id": "clip-3",
        "title": "Stream Intro - Reel Cut",
        "duration": "0:30",
        "platform": "facebook",
        "created_at": "2026-06-20",
        "status": "processing",
        "download_url": None,
    },
]


@router.get("/clips")
async def list_clips():
    """List all generated clips."""
    return CLIPS_DB


@router.get("/clips/{clip_id}")
async def get_clip(clip_id: str):
    """Get a specific clip by ID."""
    for clip in CLIPS_DB:
        if clip["id"] == clip_id:
            return clip
    return {"error": "Clip not found", "id": clip_id}, 404
