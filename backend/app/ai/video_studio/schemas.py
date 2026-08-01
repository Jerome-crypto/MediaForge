"""Story video AI schemas."""
from __future__ import annotations

from dataclasses import dataclass, field
import uuid


@dataclass(slots=True)
class ScenePlan:
    rank: int
    title: str
    description: str | None
    narrative_section: str | None
    scene_type: str
    duration_seconds: float
    start_offset_seconds: float
    text_overlay: dict | None = None
    primary_asset_id: uuid.UUID | None = None
    matched_assets: list["MatchedAssetPlan"] = field(default_factory=list)


@dataclass(slots=True)
class MatchedAssetPlan:
    asset_id: uuid.UUID
    match_score: float
    match_reason: str | None


@dataclass(slots=True)
class SubtitlePlan:
    format: str
    language: str
    content: str
    storage_path: str


@dataclass(slots=True)
class RenderPlan:
    render_type: str
    aspect_ratio: str
    resolution: str
    format: str
    storage_path: str
    duration_seconds: float
    file_size: int
    content_type: str
    width: int
    height: int
    download_url: str | None = None


@dataclass(slots=True)
class VideoScoreResult:
    scene_coverage: float
    narration_alignment: float
    text_visibility: float
    asset_utilization: float
    story_flow: float
    overall_score: float
    analysis_notes: str | None = None


@dataclass(slots=True)
class VideoGenerationResult:
    video_plan: dict
    scenes: list[ScenePlan]
    subtitles: list[SubtitlePlan]
    renders: list[RenderPlan]
    score: VideoScoreResult | None = None
