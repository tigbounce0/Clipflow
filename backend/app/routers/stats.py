"""
Dashboard stats computed from real database data.
"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Video

router = APIRouter()


@router.get("/stats")
async def get_stats(db: Session = Depends(get_db)):
    """Get account stats computed from the database."""
    total_videos = db.query(Video).count()
    total_imported = db.query(Video).filter(Video.source_url.isnot(None)).count()
    total_uploaded = db.query(Video).filter(Video.file_size_bytes > 0, Video.source_url.is_(None)).count()

    # Calculate total storage
    total_bytes = db.query(Video.file_size_bytes).all()
    storage_mb = sum(row[0] or 0 for row in total_bytes) / (1024 * 1024)

    return {
        "total_streams": total_videos,
        "total_clips": 0,  # Will be updated when clip extraction is built
        "clips_this_month": 0,
        "total_imported": total_imported,
        "total_uploaded": total_uploaded,
        "storage_used_mb": round(storage_mb, 1),
    }