"""Media intelligence API schemas."""
from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import Field

from app.schemas.common import SchemaBase


class MediaSceneResponse(SchemaBase):
    id: UUID
    rank: int
    start_seconds: float
    end_seconds: float
    duration_seconds: float
    description: str | None = None
    visual_description: str | None = None
    face_count: int | None = None
    emotion_label: str | None = None
    emotion_confidence: float | None = None


class MediaShotResponse(SchemaBase):
    id: UUID
    rank: int
    start_seconds: float
    end_seconds: float
    duration_seconds: float
    transition_type: str | None = None
    confidence: float | None = None


class MediaFrameResponse(SchemaBase):
    id: UUID
    timestamp_seconds: float
    storage_path: str
    preview_url: str | None = None
    width: int | None = None
    height: int | None = None


class MediaEntityResponse(SchemaBase):
    id: UUID
    entity_type: str
    label: str
    timestamp_seconds: float | None = None
    confidence: float | None = None


class MediaActivityResponse(SchemaBase):
    id: UUID
    activity_type: str
    start_seconds: float
    end_seconds: float
    confidence: float | None = None
    description: str | None = None


class MediaHighlightResponse(SchemaBase):
    id: UUID
    start_seconds: float
    end_seconds: float
    title: str
    reason: str | None = None
    confidence: float | None = None


class MediaOCRResponse(SchemaBase):
    id: UUID
    detected_text: str
    timestamp_seconds: float | None = None
    confidence: float | None = None


class MediaSpeakerResponse(SchemaBase):
    id: UUID
    speaker_label: str
    start_seconds: float
    end_seconds: float
    segment_count: int


class MediaTimelineEntryResponse(SchemaBase):
    id: UUID
    timestamp_seconds: float
    entry_type: str
    title: str | None = None
    content: str | None = None
    rank: int


class MediaIntelligenceJobResponse(SchemaBase):
    id: UUID
    job_type: str
    status: str
    progress_percent: int
    error_message: str | None = None


class MediaIntelligenceRecordResponse(SchemaBase):
    id: UUID
    asset_id: UUID
    project_id: UUID
    duration_seconds: float | None = None
    status: str
    progress_percent: int
    generated_at: datetime
    scenes: list[MediaSceneResponse] = Field(default_factory=list)
    shots: list[MediaShotResponse] = Field(default_factory=list)
    frames: list[MediaFrameResponse] = Field(default_factory=list)
    entities: list[MediaEntityResponse] = Field(default_factory=list)
    activities: list[MediaActivityResponse] = Field(default_factory=list)
    highlights: list[MediaHighlightResponse] = Field(default_factory=list)
    ocr_entries: list[MediaOCRResponse] = Field(default_factory=list)
    speakers: list[MediaSpeakerResponse] = Field(default_factory=list)
    timeline_entries: list[MediaTimelineEntryResponse] = Field(default_factory=list)
    jobs: list[MediaIntelligenceJobResponse] = Field(default_factory=list)


class MediaTimelineResponse(SchemaBase):
    asset_id: UUID
    duration_seconds: float | None = None
    entries: list[MediaTimelineEntryResponse] = Field(default_factory=list)


class MediaSceneListResponse(SchemaBase):
    asset_id: UUID
    items: list[MediaSceneResponse] = Field(default_factory=list)
    total: int


class MediaHighlightListResponse(SchemaBase):
    asset_id: UUID
    items: list[MediaHighlightResponse] = Field(default_factory=list)
    total: int


class MediaOCRListResponse(SchemaBase):
    asset_id: UUID
    items: list[MediaOCRResponse] = Field(default_factory=list)
    total: int


class MediaSearchHitResponse(SchemaBase):
    source: str
    timestamp_seconds: float | None = None
    title: str
    snippet: str
    score: float


class MediaSearchResponse(SchemaBase):
    asset_id: UUID
    query: str
    hits: list[MediaSearchHitResponse] = Field(default_factory=list)
    total: int
