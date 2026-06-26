"""
Clip extraction using FFmpeg.

Takes detected scenes/highlights and produces trimmed,
platform-ready short video clips (9:16 for Reels/Stories).
"""
import subprocess
import os
import uuid
from pathlib import Path
from typing import Optional


# Output directory for generated clips
CLIPS_DIR = Path("clips")
CLIPS_DIR.mkdir(exist_ok=True)


def extract_clip(
    video_path: str,
    start_time: float,
    duration: int = 30,
    output_format: str = "reels",
    output_path: Optional[str] = None,
) -> str:
    """
    Extract a clip from a video file.

    Args:
        video_path: Source video file path
        start_time: Start time in seconds
        duration: Clip duration in seconds (15-60)
        output_format: Target format ('reels', 'stories', 'feed')
        output_path: Custom output path (auto-generated if None)

    Returns:
        Path to the generated clip file
    """
    if not os.path.exists(video_path):
        raise FileNotFoundError(f"Video not found: {video_path}")

    # Clamp duration to 15-60s
    duration = max(15, min(60, duration))

    # Generate output path
    if output_path is None:
        clip_id = str(uuid.uuid4())[:8]
        output_path = str(CLIPS_DIR / f"clip_{clip_id}_{start_time:.0f}s.mp4")

    # Build FFmpeg command based on target format
    if output_format == "reels" or output_format == "stories":
        # 9:16 portrait for Reels/Stories (1080x1920)
        cmd = [
            "ffmpeg",
            "-y",
            "-ss", str(start_time),
            "-i", video_path,
            "-t", str(duration),
            "-vf", "crop=ih*9/16:ih,scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2",
            "-c:v", "libx264",
            "-preset", "fast",
            "-crf", "22",
            "-c:a", "aac",
            "-b:a", "128k",
            "-movflags", "+faststart",
            output_path,
        ]
    else:
        # 16:9 landscape for feed posts (1920x1080)
        cmd = [
            "ffmpeg",
            "-y",
            "-ss", str(start_time),
            "-i", video_path,
            "-t", str(duration),
            "-vf", "scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2",
            "-c:v", "libx264",
            "-preset", "fast",
            "-crf", "22",
            "-c:a", "aac",
            "-b:a", "128k",
            "-movflags", "+faststart",
            output_path,
        ]

    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
        if result.returncode != 0:
            raise RuntimeError(f"FFmpeg clip extraction failed: {result.stderr[:500]}")
    except subprocess.TimeoutExpired:
        raise TimeoutError("Clip extraction timed out")
    except FileNotFoundError:
        raise RuntimeError("FFmpeg not found. Install FFmpeg to use this feature.")

    return output_path


def generate_thumbnail(video_path: str, timestamp: float = 1.0) -> str:
    """
    Generate a thumbnail image from a video at the given timestamp.

    Args:
        video_path: Source video path
        timestamp: Time in seconds to capture

    Returns:
        Path to the generated thumbnail
    """
    thumb_path = str(CLIPS_DIR / f"thumb_{uuid.uuid4()[:8]}.jpg")

    cmd = [
        "ffmpeg",
        "-y",
        "-ss", str(timestamp),
        "-i", video_path,
        "-vframes", "1",
        "-q:v", "2",
        thumb_path,
    ]

    try:
        subprocess.run(cmd, capture_output=True, text=True, timeout=30, check=True)
    except subprocess.TimeoutExpired:
        raise TimeoutError("Thumbnail generation timed out")

    return thumb_path