"""
Video upload endpoint with database tracking.
Supports both direct uploads (small files) and chunked uploads (large files).
"""
from fastapi import APIRouter, UploadFile, File, Form, Depends, HTTPException, Body, Query
from fastapi.responses import JSONResponse
from pathlib import Path
from sqlalchemy.orm import Session
import mimetypes
import os
import shutil
import uuid
from typing import Optional

from app.database import get_db, init_db
from app.models import Video, VideoStatus, PlatformEnum
from app.schemas import UploadResponse

router = APIRouter()

UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)

CHUNKS_DIR = Path("chunks")
CHUNKS_DIR.mkdir(exist_ok=True)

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
CHUNK_SIZE = 5 * 1024 * 1024  # 5MB chunks


@router.on_event("startup")
async def startup():
    init_db()


# ── Direct Upload (small files, existing endpoint) ──

@router.post("/upload", response_model=UploadResponse)
async def upload_video(
    file: UploadFile = File(...),
    platform: str = Form(...),
    db: Session = Depends(get_db),
):
    """
    Upload a video file for processing (single request, for files < 20MB).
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
        raise HTTPException(status_code=413, detail="File too large. Maximum size is 2GB. Use chunked upload for files > 20MB.")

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


# ── Chunked Upload (large files) ──

@router.post("/upload/init")
async def init_chunked_upload(
    filename: str = Body(...),
    file_size: int = Body(...),
    total_chunks: int = Body(...),
    platform: str = Body(...),
    db: Session = Depends(get_db),
):
    """
    Initialize a chunked upload session.
    Returns an upload_id that subsequent chunk requests will reference.
    """
    if platform not in (p.value for p in PlatformEnum):
        raise HTTPException(status_code=400, detail="Invalid platform.")

    if file_size > MAX_FILE_SIZE:
        raise HTTPException(status_code=413, detail="File too large. Maximum size is 2GB.")

    if total_chunks < 1:
        raise HTTPException(status_code=400, detail="total_chunks must be at least 1.")

    # Validate extension
    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type '{ext}'. Allowed: {', '.join(ALLOWED_EXTENSIONS)}",
        )

    upload_id = str(uuid.uuid4())
    chunk_dir = CHUNKS_DIR / upload_id
    chunk_dir.mkdir(parents=True, exist_ok=True)

    # Write metadata file so we can resume / validate later
    metadata = {
        "upload_id": upload_id,
        "filename": filename,
        "file_size": file_size,
        "total_chunks": total_chunks,
        "platform": platform,
        "ext": ext,
    }
    import json
    (chunk_dir / "metadata.json").write_text(json.dumps(metadata))

    return {
        "upload_id": upload_id,
        "total_chunks": total_chunks,
        "chunk_size": CHUNK_SIZE,
        "message": f"Chunked upload initialized. Upload {total_chunks} chunks to /api/upload/{upload_id}/chunk",
    }


@router.post("/upload/{upload_id}/chunk")
async def upload_chunk(
    upload_id: str,
    chunk_index: int = Query(...),
    file: UploadFile = File(...),
):
    """
    Upload a single chunk of a file.
    Chunks are stored as individual files in chunks/<upload_id>/.
    """
    chunk_dir = CHUNKS_DIR / upload_id
    if not chunk_dir.exists():
        raise HTTPException(status_code=404, detail="Upload session not found")

    # Read chunk data
    try:
        data = await file.read()
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to read chunk: {str(e)}")

    if len(data) == 0:
        raise HTTPException(status_code=400, detail="Empty chunk.")

    # Store chunk
    chunk_path = chunk_dir / f"chunk_{chunk_index:06d}"
    try:
        chunk_path.write_bytes(data)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to store chunk: {str(e)}")

    return {
        "upload_id": upload_id,
        "chunk_index": chunk_index,
        "size_bytes": len(data),
        "message": f"Chunk {chunk_index} uploaded.",
    }


@router.post("/upload/{upload_id}/complete")
async def complete_chunked_upload(
    upload_id: str,
    platform: Optional[str] = Query(None),
    db: Session = Depends(get_db),
):
    """
    Reassemble all chunks into the final video file,
    create the database record, and clean up temp files.
    """
    import json

    chunk_dir = CHUNKS_DIR / upload_id
    if not chunk_dir.exists():
        raise HTTPException(status_code=404, detail="Upload session not found")

    # Load metadata
    metadata_path = chunk_dir / "metadata.json"
    if not metadata_path.exists():
        raise HTTPException(status_code=400, detail="Upload metadata not found. Session may be corrupt.")

    metadata = json.loads(metadata_path.read_text())
    total_chunks = metadata["total_chunks"]
    filename = metadata["filename"]
    original_ext = metadata["ext"]
    platform = platform or metadata.get("platform", "tiktok")

    # Verify all chunks are present
    missing_chunks = []
    for i in range(total_chunks):
        chunk_path = chunk_dir / f"chunk_{i:06d}"
        if not chunk_path.exists():
            missing_chunks.append(i)

    if missing_chunks:
        raise HTTPException(
            status_code=400,
            detail=f"Missing chunks: {missing_chunks}. Cannot reassemble yet.",
        )

    # Create video record in DB first
    video = Video(
        original_filename=filename,
        filename=filename,
        file_path="",
        file_size_bytes=metadata["file_size"],
        platform=platform,
        status=VideoStatus.UPLOADED.value,
    )
    db.add(video)
    db.flush()

    # Reassemble: write chunks in order to final file
    stored_filename = f"{video.id}{original_ext}"
    dest_path = UPLOAD_DIR / stored_filename

    try:
        with open(dest_path, "wb") as outfile:
            for i in range(total_chunks):
                chunk_path = chunk_dir / f"chunk_{i:06d}"
                data = chunk_path.read_bytes()
                outfile.write(data)
                # Free memory by deleting chunk as we go
                chunk_path.unlink()
    except Exception as e:
        db.rollback()
        # If the video.id was already used, this is problematic, let's handle gracefully
        if dest_path.exists():
            dest_path.unlink()
        raise HTTPException(status_code=500, detail=f"Failed to reassemble chunks: {str(e)}")

    # Update video record
    video.file_path = str(dest_path)
    db.commit()
    db.refresh(video)

    # Clean up chunk directory and metadata
    try:
        shutil.rmtree(chunk_dir)
    except Exception:
        pass  # Non-critical cleanup

    return UploadResponse(
        id=video.id,
        filename=video.original_filename,
        platform=video.platform,
        file_size_bytes=video.file_size_bytes,
        status=video.status,
        message="Chunked upload complete. File reassembled successfully.",
    )


# ── List & Get Videos (unchanged) ──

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