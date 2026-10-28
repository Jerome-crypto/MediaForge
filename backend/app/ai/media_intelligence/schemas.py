"""Media intelligence AI schemas."""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(slots=True)
class ScenePlan:
    rank: int
    start_seconds: float
    end_seconds: float
    duration_seconds: float
    description: str | None = None
    visual_description: str | None = None
    face_count: int | None = None
    emotion_label: str | None = None
    emotion_confidence: float | None = None


@dataclass(slots=True)
class ShotPlan:
    rank: int
    start_seconds: float
    end_seconds: float
    duration_seconds: float
    scene_rank: int | None = None
    transition_type: str | None = None
    confidence: float | None = None


@dataclass(slots=True)
class FramePlan:
    timestamp_seconds: float
    storage_path: str
    scene_rank: int | None = None
    width: int | None = None
    height: int | None = None
    metadata: dict | None = None
    image_bytes: bytes | None = None



@dataclass(slots=True)
class EntityPlan:
    entity_type: str
    label: str
    timestamp_seconds: float | None = None
    confidence: float | None = None


@dataclass(slots=True)
class ActivityPlan:
    activity_type: str
    start_seconds: float
    end_seconds: float
    confidence: float | None = None
    description: str | None = None


@dataclass(slots=True)
class HighlightPlan:
    start_seconds: float
    end_seconds: float
    title: str
    reason: str | None = None
    confidence: float | None = None


@dataclass(slots=True)
class OCRPlan:
    detected_text: str
    timestamp_seconds: float | None = None
    confidence: float | None = None


@dataclass(slots=True)
class SpeakerPlan:
    speaker_label: str
    start_seconds: float
    end_seconds: float
    segment_count: int = 1


@dataclass(slots=True)
class TimelineEntryPlan:
    timestamp_seconds: float
    entry_type: str
    title: str | None = None
    content: str | None = None
    metadata: dict | None = None
    rank: int = 0


@dataclass(slots=True)
class MediaAnalysisResult:
    duration_seconds: float | None
    scenes: list[ScenePlan] = field(default_factory=list)
    shots: list[ShotPlan] = field(default_factory=list)
    frames: list[FramePlan] = field(default_factory=list)
    entities: list[EntityPlan] = field(default_factory=list)
    activities: list[ActivityPlan] = field(default_factory=list)
    highlights: list[HighlightPlan] = field(default_factory=list)
    ocr_entries: list[OCRPlan] = field(default_factory=list)
    speakers: list[SpeakerPlan] = field(default_factory=list)
    timeline: list[TimelineEntryPlan] = field(default_factory=list)
