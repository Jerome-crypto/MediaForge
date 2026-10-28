"""Thumbnail generation schemas."""
from __future__ import annotations

import uuid
from pydantic import Field

from app.schemas.common import SchemaBase


class GenerateThumbnailRequest(SchemaBase):
    project_id: uuid.UUID
    asset_id: uuid.UUID | None = None
    title: str = Field(..., min_length=1, max_length=200, description="Main headline text on thumbnail")
    subtitle: str | None = Field(None, max_length=150, description="Optional supporting subtitle")
    badge_text: str | None = Field(None, max_length=50, description="Optional callout badge (e.g., 'MUST WATCH')")
    aspect_ratio: str = Field("16:9", description="'16:9', '9:16', or '1:1'")
    style: str = Field("bold_yellow", description="'bold_yellow', 'clean_white', 'neon_cyber', 'minimal_dark'")
    timestamp_seconds: float | None = Field(None, ge=0.0, description="Timestamp to extract frame from video")


class ThumbnailResponse(SchemaBase):
    asset_id: uuid.UUID
    project_id: uuid.UUID
    download_url: str
    aspect_ratio: str
    width: int
    height: int
    file_size: int
    title: str
    file_name: str
