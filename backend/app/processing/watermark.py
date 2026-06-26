"""
Watermark overlay for free-tier exports.
Uses FFmpeg to overlay a Cliplynne watermark on exported clips.
"""
import subprocess
import os
from pathlib import Path


def apply_watermark(input_path: str, output_path: str, text: str = "Cliplynne") -> str:
    """
    Add a watermark overlay to a video using FFmpeg drawtext filter.

    Args:
        input_path: Source video file
        output_path: Output video file path
        text: Watermark text

    Returns:
        Path to the watermarked video
    """
    cmd = [
        "ffmpeg",
        "-y",
        "-i", input_path,
        "-vf", f"drawtext=text='{text}':fontsize=24:fontcolor=white@0.5:x=10:y=10:box=1:boxcolor=black@0.3",
        "-c:a", "copy",
        output_path,
    ]

    try:
        subprocess.run(cmd, capture_output=True, text=True, timeout=120, check=True)
    except subprocess.TimeoutExpired:
        raise TimeoutError("Watermark generation timed out")
    except subprocess.CalledProcessError as e:
        raise RuntimeError(f"Watermark failed: {e.stderr[:200]}")
    except FileNotFoundError:
        raise RuntimeError("FFmpeg not found")

    return output_path


def should_watermark(user_tier: str) -> bool:
    """Check if a user's tier requires watermark on exports."""
    return user_tier in ("free", None)