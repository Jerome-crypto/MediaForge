"""Story video API schemas."""
from __future__ import annotations

import uuid

from pydantic import Field

from app.schemas.common import SchemaBase


class BrandSettings(SchemaBase):
    logo_path: str | None = None
    primary_color: str | None = None
    secondary_color: str | None = None
    watermark_text: str | None = None
    intro_title: str | None = None
    outro_title: str | None = None
    music_path: str | None = None
    music_volume: float = Field(default=0.25, ge=0.0, le=1.0)


class VideoSceneAssetResponse(SchemaBase):
    id: uuid.UUID
    asset_id: uuid.UUID
    match_score: float
    match_reason: str | None


class VideoSceneResponse(SchemaBase):
    id: uuid.UUID
    rank: int
    title: str
    description: str | None
    narrative_section: str | None
    scene_type: str
    duration_seconds: float
    start_offset_seconds: float
    text_overlay_json: str | None
    primary_asset_id: uuid.UUID | None
    matched_assets: list[VideoSceneAssetResponse] = Field(default_factory=list)


class VideoRenderResponse(SchemaBase):
    id: uuid.UUID
    render_type: str
    aspect_ratio: str
    resolution: str
    format: str
    storage_path: str
    duration_seconds: float | None
    file_size: int
    content_type: str
    width: int | None
    height: int | None
    download_url: str | None = None


class SubtitleFileResponse(SchemaBase):
    id: uuid.UUID
    format: str
    language: str
    storage_path: str
    download_url: str | None = None


class VideoJobResponse(SchemaBase):
    id: uuid.UUID
    job_type: str
    status: str
    progress_percent: int
    error_message: str | None


class VideoScoreResponse(SchemaBase):
    id: uuid.UUID
    scene_coverage: float
    narration_alignment: float
    text_visibility: float
    asset_utilization: float
    story_flow: float
    overall_score: float
    analysis_notes: str | None


class VideoProjectResponse(SchemaBase):
    id: uuid.UUID
    project_id: uuid.UUID
    story_id: uuid.UUID
    narration_id: uuid.UUID | None
    template_type: str
    aspect_ratios_json: str
    resolution: str
    brand_json: str | None
    video_plan_json: str | None
    status: str
    progress_percent: int
    error_message: str | None
    scenes: list[VideoSceneResponse] = Field(default_factory=list)
    renders: list[VideoRenderResponse] = Field(default_factory=list)
    subtitles: list[SubtitleFileResponse] = Field(default_factory=list)
    jobs: list[VideoJobResponse] = Field(default_factory=list)
    scores: list[VideoScoreResponse] = Field(default_factory=list)


class VideoProjectListResponse(SchemaBase):
    items: list[VideoProjectResponse]
    total: int


class GenerateVideoRequest(SchemaBase):
    project_id: uuid.UUID
    story_id: uuid.UUID
    narration_id: uuid.UUID | None = None
    template_type: str = "ngo_impact_story"
    aspect_ratios: list[str] = Field(default_factory=lambda: ["16_9", "9_16", "1_1"])
    resolution: str = "1080p"
    brand: BrandSettings | None = None
    background: bool = True


class GenerateVideoResponse(SchemaBase):
    item: VideoProjectResponse
    enqueued: bool = False


class RegenerateVideoRequest(SchemaBase):
    video_project_id: uuid.UUID
    template_type: str | None = None
    aspect_ratios: list[str] | None = None
    resolution: str | None = None


class GenerateClipsRequest(SchemaBase):
    project_id: uuid.UUID
    asset_id: uuid.UUID | None = None
    preset: str = "social_reel"
    max_clips: int = Field(default=3, ge=1, le=5)
    min_duration_s: float = Field(default=20.0, ge=5.0)
    max_duration_s: float = Field(default=55.0, le=180.0)


class GeneratedClipResponse(SchemaBase):
    asset_id: str
    file_name: str
    title: str
    reason: str
    start_seconds: float
    end_seconds: float
    duration_seconds: float
    download_url: str
    file_size: int
    aspect_ratio: str = "9:16"
    captions_burned: int = 0


class GenerateClipsResponse(SchemaBase):
    clips: list[GeneratedClipResponse]
    total: int

