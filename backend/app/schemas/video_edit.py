"""Pydantic schemas for AI video editing."""
from __future__ import annotations

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import Field

from app.schemas.common import SchemaBase

EditPresetName = Literal["podcast", "social_reel", "documentary", "corporate", "ngo_awareness"]
AspectRatioOverride = Literal["16:9", "9:16", "1:1"]


class VideoEditRequest(SchemaBase):
    asset_id: UUID = Field(description="Source video asset to edit")
    preset: EditPresetName = Field(description="Style preset to apply")
    remove_silences: bool = Field(default=True, description="Detect and remove silent sections")
    apply_bg_blur: bool = Field(default=False, description="Blur the background behind subject")
    target_aspect_ratio: AspectRatioOverride | None = Field(
        default=None,
        description="Override preset aspect ratio (16:9 / 9:16 / 1:1)",
    )
    brand_caption_colour: str | None = Field(
        default=None,
        description="ASS colour override for karaoke highlight e.g. &H0000FFFF",
    )


class VideoEditJobResponse(SchemaBase):
    job_id: UUID
    status: str
    preset: str
    progress_percent: int = 0
    # Set once completed
    edited_asset_id: UUID | None = None
    download_url: str | None = None
    processing_seconds: float | None = None
    silences_removed: int = 0
    captions_generated: int = 0
    error_message: str | None = None
    created_at: datetime
    completed_at: datetime | None = None


class PresetInfo(SchemaBase):
    name: str
    display_name: str
    description: str
    default_aspect_ratio: str
    target_lufs: float


class PresetListResponse(SchemaBase):
    presets: list[PresetInfo]
