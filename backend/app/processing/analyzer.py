"""
Orchestrator for the clip analysis pipeline.

Coordinates scene detection, highlight identification,
and clip generation. Produces a list of potential clips
with relevance scores.
"""
import os
from pathlib import Path
from typing import List, Dict, Optional
from datetime import datetime

from app.processing.scene_detection import (
    detect_scene_changes,
    analyze_audio_peaks,
    get_video_duration,
)
from app.processing.clip_extraction import extract_clip, generate_thumbnail


# Analysis results directory
ANALYSIS_DIR = Path("analysis_results")
ANALYSIS_DIR.mkdir(exist_ok=True)


def analyze_video(
    video_path: str,
    video_id: str,
    clip_duration: int = 30,
    scene_threshold: float = 0.3,
) -> Dict:
    """
    Full analysis pipeline for a video.

    1. Detect scene changes
    2. Analyze audio for energy peaks
    3. Identify highlight segments
    4. Generate preview clips

    Args:
        video_path: Path to the source video
        video_id: Database ID for the video
        clip_duration: Target clip length in seconds
        scene_threshold: Scene change sensitivity

    Returns:
        Analysis result with detected highlights
    """
    if not os.path.exists(video_path):
        raise FileNotFoundError(f"Video not found: {video_path}")

    duration = get_video_duration(video_path)
    if duration is None or duration == 0:
        raise ValueError(f"Could not determine video duration")

    # Step 1: Detect scene changes
    scene_changes = detect_scene_changes(video_path, scene_threshold)

    # Step 2: Analyze audio
    audio_profile = analyze_audio_peaks(video_path)

    # Step 3: Identify highlight segments
    highlights = identify_highlights(
        video_path=video_path,
        duration=duration,
        scene_changes=scene_changes,
        clip_duration=clip_duration,
    )

    # Step 4: Generate thumbnails for each highlight
    for highlight in highlights:
        try:
            thumb = generate_thumbnail(video_path, highlight["start_time"])
            highlight["thumbnail_path"] = thumb
        except Exception:
            highlight["thumbnail_path"] = None

    result = {
        "video_id": video_id,
        "duration_seconds": duration,
        "scene_changes_count": len(scene_changes),
        "scene_changes": scene_changes[:50],  # Limit to first 50
        "audio_profile": audio_profile,
        "highlights": highlights,
        "analyzed_at": datetime.utcnow().isoformat(),
    }

    # Save analysis results
    result_path = ANALYSIS_DIR / f"{video_id}_analysis.json"
    import json
    with open(result_path, "w") as f:
        json.dump(result, f, indent=2, default=str)

    return result


def identify_highlights(
    video_path: str,
    duration: float,
    scene_changes: List[Dict],
    clip_duration: int = 30,
) -> List[Dict]:
    """
    Identify the best moments to clip based on scene changes.

    Strategy:
    - Scenes are truncated to clip_duration
    - Scenes near the beginning (first 10%) and end (last 10%) are excluded
      to avoid intro/outro content
    - Each scene change is a potential clip start point
    - Score is based on position; distributed evenly through the video

    Args:
        video_path: Source video path (for duration info)
        duration: Total video duration in seconds
        scene_changes: List of detected scene changes
        clip_duration: Desired clip length

    Returns:
        List of highlight segments with scores
    """
    highlights = []
    margin = duration * 0.1  # Skip first and last 10%

    # Scene changes are good clip boundaries
    for scene in scene_changes:
        ts = scene["timestamp"]

        # Skip intro/outro zones
        if ts < margin or ts > (duration - margin):
            continue

        # Skip if too close to the end
        if ts + clip_duration > duration:
            continue

        # Score: distribute evenly, prefer clearer scene changes
        score = min(1.0, scene.get("score", 0.3) * 2)

        highlights.append({
            "start_time": round(ts, 1),
            "end_time": round(min(ts + clip_duration, duration), 1),
            "duration": clip_duration,
            "score": round(score, 2),
            "type": "scene_transition",
            "label": f"Scene at {format_timestamp(ts)}",
        })

    # If no scene changes detected, create evenly-spaced clips
    if not highlights and duration >= 30:
        num_clips = min(5, int(duration / 60) + 1)
        interval = duration / (num_clips + 1)

        for i in range(1, num_clips + 1):
            ts = interval * i
            if ts < margin or ts + clip_duration > duration - margin:
                continue

            highlights.append({
                "start_time": round(ts, 1),
                "end_time": round(min(ts + clip_duration, duration), 1),
                "duration": clip_duration,
                "score": round(0.5, 2),
                "type": "evenly_spaced",
                "label": f"Highlight {i} at {format_timestamp(ts)}",
            })

    # Sort by score descending, limit to top 10
    highlights.sort(key=lambda h: h["score"], reverse=True)
    return highlights[:10]


def format_timestamp(seconds: float) -> str:
    """Format seconds as MM:SS."""
    m = int(seconds // 60)
    s = int(seconds % 60)
    return f"{m:02d}:{s:02d}"