"""
API endpoints for triggering video analysis and retrieving clips.
"""
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional

from app.database import get_db
from app.models import Video, VideoStatus
from app.processing.analyzer import analyze_video
from app.processing.clip_extraction import extract_clip, CLIPS_DIR

router = APIRouter()


class AnalysisRequest(BaseModel):
    clip_duration: int = 30
    scene_threshold: float = 0.3


class ClipExportRequest(BaseModel):
    highlight_index: int = 0
    output_format: str = "reels"  # reels, stories, feed


@router.post("/videos/{video_id}/analyze")
async def analyze_video_endpoint(
    video_id: str,
    req: AnalysisRequest = AnalysisRequest(),
    background_tasks: BackgroundTasks = None,
    db: Session = Depends(get_db),
):
    """
    Trigger AI analysis on a video to detect highlights.

    Returns immediately with analysis results.
    """
    video = db.query(Video).filter(Video.id == video_id).first()
    if not video:
        raise HTTPException(status_code=404, detail="Video not found")

    if not video.file_path or video.file_size_bytes == 0:
        raise HTTPException(status_code=400, detail="Video file not available for analysis")

    # Update status
    video.status = VideoStatus.PROCESSING.value
    db.commit()

    try:
        result = analyze_video(
            video_path=video.file_path,
            video_id=video.id,
            clip_duration=req.clip_duration,
            scene_threshold=req.scene_threshold,
        )

        video.status = VideoStatus.COMPLETED.value
        db.commit()

        return {
            "status": "completed",
            "video_id": video_id,
            "duration_seconds": result["duration_seconds"],
            "scene_changes_count": result["scene_changes_count"],
            "highlights_count": len(result["highlights"]),
            "highlights": result["highlights"],
        }
    except (FileNotFoundError, ValueError, RuntimeError, TimeoutError) as e:
        video.status = VideoStatus.FAILED.value
        db.commit()
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/videos/{video_id}/export-clip")
async def export_clip(
    video_id: str,
    req: ClipExportRequest,
    db: Session = Depends(get_db),
):
    """
    Generate a trimmed clip from a video at the specified highlight.

    Returns the file path to the generated clip.
    """
    video = db.query(Video).filter(Video.id == video_id).first()
    if not video:
        raise HTTPException(status_code=404, detail="Video not found")

    if not video.file_path:
        raise HTTPException(status_code=400, detail="Video file not available")

    # Run analysis to get highlights (or use cached result)
    try:
        result = analyze_video(
            video_path=video.file_path,
            video_id=video.id,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Analysis failed: {str(e)}")

    if req.highlight_index >= len(result["highlights"]):
        raise HTTPException(
            status_code=400,
            detail=f"Highlight index {req.highlight_index} out of range. Only {len(result['highlights'])} highlights found.",
        )

    highlight = result["highlights"][req.highlight_index]

    try:
        clip_path = extract_clip(
            video_path=video.file_path,
            start_time=highlight["start_time"],
            duration=highlight["duration"],
            output_format=req.output_format,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Clip extraction failed: {str(e)}")

    return {
        "clip_path": clip_path,
        "start_time": highlight["start_time"],
        "end_time": highlight["end_time"],
        "duration": highlight["duration"],
        "format": req.output_format,
        "label": highlight["label"],
    }


@router.get("/videos/{video_id}/analysis")
async def get_analysis(video_id: str, db: Session = Depends(get_db)):
    """
    Get cached analysis results for a video.
    """
    import json
    from pathlib import Path

    analysis_path = Path("analysis_results") / f"{video_id}_analysis.json"
    if not analysis_path.exists():
        raise HTTPException(status_code=404, detail="No analysis found for this video. Run analysis first.")

    try:
        with open(analysis_path) as f:
            data = json.load(f)
        return data
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to read analysis: {str(e)}")


@router.get("/clips")
async def list_generated_clips():
    """List all generated clip files."""
    clips = []
    if CLIPS_DIR.exists():
        for f in sorted(CLIPS_DIR.iterdir()):
            if f.suffix == ".mp4":
                clips.append({
                    "filename": f.name,
                    "path": str(f),
                    "size_bytes": f.stat().st_size,
                })
    return clips