"""
Pydantic schemas for API request/response validation.
"""
from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


class UploadResponse(BaseModel):
    id: str
    filename: str
    platform: str
    file_size_bytes: int
    status: str
    message: str = "Upload successful."


class VideoMetadata(BaseModel):
    id: str
    filename: str
    original_filename: str
    file_size_bytes: int
    platform: str
    status: str
    duration_seconds: Optional[float] = None
    source_url: Optional[str] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None


class PlatformImportRequest(BaseModel):
    platform: str = Field(..., description="tiktok, instagram, or facebook")
    source_url: str = Field(..., description="URL of the live stream to import")
    user_id: Optional[str] = None


class PlatformImportResponse(BaseModel):
    id: str
    platform: str
    source_url: str
    status: str = "queued"
    message: str