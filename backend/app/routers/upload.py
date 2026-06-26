"""
Video upload endpoint with database tracking.
"""
from fastapi import APIRouter, UploadFile, File, Form, Depends, HTTPException
from pathlib import Path
from sqlalchemy.orm import Session
import mimetypes
import os
import shutil

from app.database import get_db, init_db
from app.models import Video, VideoStatus, PlatformEnum
from app.schemas import UploadResponse

router = APIRouter()

UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)

# Allowed video MIME types
ALLOWED_MIME_TYPES = {
    "video/mp4",
    "video/quicktime",  # .mov
    "video/x-msvideo",  # .avi
    "video/webm",
    "video/x-matroska",  # .mkv
    "video/ogg",
}

ALLOWED_EXTENSIONS = {".mp4", ".mov", ".avi", ".webm", ".mkv", ".ogv"}

MAX_FILE_SIZE = 2 * 1024 * 1024 * 1024  # 2GB


@router.on_event("startup")
async def startup():
    init_db()


@router.post("/upload", response_model=UploadResponse)
async def upload_video(
    file: UploadFile = File(...),
    platform: str = Form(...),
    db: Session = Depends(get_db),
):
    """
    Upload a video file for processing.

    - Validates file type and size
    - Stores the file on disk
    - Records metadata in the database
    """
    if platform not in (p.value for p in PlatformEnum):
        raise HTTPException(status_code=400, detail=f"Invalid platform. Must be one of: {', '.join(p.value for p in PlatformEnum)}")

    # Validate file extension
    if file.filename:
        ext = Path(file.filename).suffix.lower()
        if ext not in ALLOWED_EXTENSIONS:
            raise HTTPException(
                status_code=400,
                detail=f"Unsupported file type '{ext}'. Allowed: {', '.join(ALLOWED_EXTENSIONS)}",
            )
    else:
        ext = ".mp4"

    # Read content (with size check)
    try:
        content = await file.read()
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to read uploaded file: {str(e)}")

    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(status_code=413, detail="File too large. Maximum size is 2GB.")

    if len(content) == 0:
        raise HTTPException(status_code=400, detail="Empty file uploaded.")

    # Check MIME type via mimetypes
    mime_type, _ = mimetypes.guess_type(file.filename or "video.mp4")
    if mime_type and mime_type not in ALLOWED_MIME_TYPES:
        raise HTTPException(status_code=400, detail=f"Unsupported media type '{mime_type}'.")

    # Create database record
    video = Video(
        original_filename=file.filename or "untitled.mp4",
        filename=f"{Path(file.filename).stem if file.filename else 'video'}{ext}",
        file_path="",  # will update after save
        file_size_bytes=len(content),
        platform=platform,
        status=VideoStatus.UPLOADED.value,
    )
    db.add(video)
    db.flush()  # get the ID

    # Save file to disk
    stored_filename = f"{video.id}{ext}"
    dest_path = UPLOAD_DIR / stored_filename
    try:
        dest_path.write_bytes(content)
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Failed to save file: {str(e)}")

    # Update file path in DB
    video.file_path = str(dest_path)
    db.commit()
    db.refresh(video)

    return UploadResponse(
        id=video.id,
        filename=video.original_filename,
        platform=video.platform,
        file_size_bytes=video.file_size_bytes,
        status=video.status,
        message="Upload successful. Video queued for AI processing.",
    )


@router.get("/videos", response_model=list)
async def list_videos(db: Session = Depends(get_db)):
    """List all uploaded videos with metadata."""
    videos = db.query(Video).order_by(Video.created_at.desc()).all()
    return [v.to_dict() for v in videos]


@router.get("/videos/{video_id}")
async def get_video(video_id: str, db: Session = Depends(get_db)):
    """Get a specific video's metadata."""
    video = db.query(Video).filter(Video.id == video_id).first()
    if not video:
        raise HTTPException(status_code=404, detail="Video not found")
    return video.to_dict()