"""
Scene detection using FFmpeg.

Analyzes video files to detect scene changes and identify
potential highlight moments based on visual transitions and audio levels.
"""
import subprocess
import json
import re
import os
from pathlib import Path
from typing import List, Dict, Optional


def detect_scene_changes(video_path: str, threshold: float = 0.3) -> List[Dict]:
    """
    Use FFmpeg's scene detection filter to find scene changes.

    Args:
        video_path: Path to the video file
        threshold: Scene change sensitivity (0.0-1.0, lower = more sensitive)

    Returns:
        List of scene change events with timestamps and scores
    """
    if not os.path.exists(video_path):
        raise FileNotFoundError(f"Video not found: {video_path}")

    cmd = [
        "ffmpeg",
        "-i", video_path,
        "-filter:v", f"select='gt(scene,{threshold})',showinfo",
        "-f", "null",
        "-"
    ]

    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
        output = result.stderr
    except subprocess.TimeoutExpired:
        raise TimeoutError("Scene detection timed out")
    except FileNotFoundError:
        raise RuntimeError("FFmpeg not found. Install FFmpeg to use this feature.")

    # Parse showinfo output for scene changes
    scenes = []
    pattern = r"pts_time:([\d.]+)"
    for line in output.split("\n"):
        if "pts_time" in line:
            match = re.search(pattern, line)
            if match:
                scenes.append({
                    "timestamp": float(match.group(1)),
                    "type": "scene_change",
                    "score": threshold,
                })

    return scenes


def analyze_audio_peaks(video_path: str) -> List[Dict]:
    """
    Analyze audio levels to detect high-energy moments (cheering, music peaks, etc.).

    Args:
        video_path: Path to the video file

    Returns:
        List of audio peak events with timestamps and levels
    """
    if not os.path.exists(video_path):
        raise FileNotFoundError(f"Video not found: {video_path}")

    # Extract audio volume stats using FFmpeg's volumedetect
    cmd = [
        "ffmpeg",
        "-i", video_path,
        "-af", "volumedetect",
        "-f", "null",
        "-"
    ]

    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
        output = result.stderr
    except subprocess.TimeoutExpired:
        raise TimeoutError("Audio analysis timed out")
    except FileNotFoundError:
        raise RuntimeError("FFmpeg not found")

    # Parse mean_volume and max_volume
    mean_volume = None
    max_volume = None
    for line in output.split("\n"):
        if "mean_volume" in line:
            match = re.search(r"mean_volume:\s*([-\d.]+)", line)
            if match:
                mean_volume = float(match.group(1))
        if "max_volume" in line:
            match = re.search(r"max_volume:\s*([-\d.]+)", line)
            if match:
                max_volume = float(match.group(1))

    return [
        {
            "timestamp": 0,
            "type": "audio_profile",
            "mean_volume": mean_volume,
            "max_volume": max_volume,
        }
    ]


def get_video_duration(video_path: str) -> Optional[float]:
    """Get video duration in seconds using FFprobe."""
    cmd = [
        "ffprobe",
        "-v", "error",
        "-show_entries", "format=duration",
        "-of", "json",
        video_path,
    ]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        data = json.loads(result.stdout)
        return float(data["format"]["duration"])
    except (json.JSONDecodeError, KeyError, subprocess.TimeoutExpired):
        return None