"""Pydantic schemas for AI video editing."""
from __future__ import annotations

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import Field

from app.schemas.common import SchemaBase

EditPresetName = str
AspectRatioOverride = Literal["16:9", "9:16", "1:1"]


class MotionGraphicsRequest(SchemaBase):
    """Per-job motion graphics overlay configuration."""
    title: str = Field(default="", description="Intro title / show name displayed at the start")
    speaker_name: str = Field(default="", description="Speaker name for lower-third card")
    speaker_role: str = Field(default="", description="Speaker role / job title for lower-third")
    accent_colour: str = Field(default="#15803D", description="Hex accent colour e.g. #15803D")
    show_intro: bool = Field(default=True, description="Render fade-in intro title")
    show_lower_third: bool = Field(default=True, description="Render lower-third speaker card")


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
    motion_graphics: MotionGraphicsRequest | None = Field(
        default=None,
        description="Motion graphics overlays (intro title + lower-third speaker card)",
    )
    music_mood: str | None = Field(
        default=None,
        description=(
            "Background music mood: upbeat | corporate | cinematic | documentary | "
            "social_hype | calm | emotional | none"
        ),
    )


class VideoEditJobResponse(SchemaBase):
    job_id: UUID
    status: str
    preset: str
    progress_percent: int = 0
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
