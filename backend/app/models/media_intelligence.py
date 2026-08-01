"""Media intelligence ORM models."""
from __future__ import annotations

import enum
import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, Float, ForeignKey, Integer, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPKMixin, _utcnow

if TYPE_CHECKING:
    from app.models.asset import Asset
    from app.models.project import Project


class MediaIntelligenceStatus(str, enum.Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class MediaIntelligenceJobType(str, enum.Enum):
    SCENE_DETECTION = "scene_detection"
    OCR = "ocr"
    FRAME_EXTRACTION = "frame_extraction"
    ACTIVITY_DETECTION = "activity_detection"
    HIGHLIGHT_DETECTION = "highlight_detection"
    MEDIA_INDEXING = "media_indexing"
    FULL_ANALYSIS = "full_analysis"


class TimelineEntryType(str, enum.Enum):
    TRANSCRIPT = "transcript"
    SCENE = "scene"
    SPEAKER = "speaker"
    ACTIVITY = "activity"
    OCR = "ocr"
    VISUAL = "visual"
    HIGHLIGHT = "highlight"


class MediaIntelligenceRecord(Base, UUIDPKMixin, TimestampMixin):
    __tablename__ = "media_intelligence_records"

    asset_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("assets.id", ondelete="CASCADE"), unique=True, index=True
    )
    project_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    duration_seconds: Mapped[float | None] = mapped_column(Float, nullable=True)
    status: Mapped[str] = mapped_column(
        String(32), nullable=False, default=MediaIntelligenceStatus.PENDING.value, index=True
    )
    progress_percent: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    generated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )

    asset: Mapped[Asset] = relationship("Asset", back_populates="media_intelligence")
    project: Mapped[Project] = relationship("Project", back_populates="media_intelligence_records")
    scenes: Mapped[list[MediaScene]] = relationship(
        "MediaScene", back_populates="media_record", cascade="all, delete-orphan"
    )
    shots: Mapped[list[MediaShot]] = relationship(
        "MediaShot", back_populates="media_record", cascade="all, delete-orphan"
    )
    frames: Mapped[list[MediaFrame]] = relationship(
        "MediaFrame", back_populates="media_record", cascade="all, delete-orphan"
    )
    entities: Mapped[list[MediaEntity]] = relationship(
        "MediaEntity", back_populates="media_record", cascade="all, delete-orphan"
    )
    activities: Mapped[list[MediaActivity]] = relationship(
        "MediaActivity", back_populates="media_record", cascade="all, delete-orphan"
    )
    highlights: Mapped[list[MediaHighlight]] = relationship(
        "MediaHighlight", back_populates="media_record", cascade="all, delete-orphan"
    )
    ocr_entries: Mapped[list[MediaOCR]] = relationship(
        "MediaOCR", back_populates="media_record", cascade="all, delete-orphan"
    )
    speakers: Mapped[list[MediaSpeaker]] = relationship(
        "MediaSpeaker", back_populates="media_record", cascade="all, delete-orphan"
    )
    timeline_entries: Mapped[list[MediaTimelineEntry]] = relationship(
        "MediaTimelineEntry", back_populates="media_record", cascade="all, delete-orphan"
    )
    jobs: Mapped[list[MediaIntelligenceJob]] = relationship(
        "MediaIntelligenceJob", back_populates="media_record", cascade="all, delete-orphan"
    )


class MediaScene(Base, UUIDPKMixin, TimestampMixin):
    __tablename__ = "media_scenes"

    media_record_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("media_intelligence_records.id", ondelete="CASCADE"), index=True
    )
    rank: Mapped[int] = mapped_column(Integer, nullable=False)
    start_seconds: Mapped[float] = mapped_column(Float, nullable=False)
    end_seconds: Mapped[float] = mapped_column(Float, nullable=False)
    duration_seconds: Mapped[float] = mapped_column(Float, nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    visual_description: Mapped[str | None] = mapped_column(Text, nullable=True)
    face_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    emotion_label: Mapped[str | None] = mapped_column(String(32), nullable=True)
    emotion_confidence: Mapped[float | None] = mapped_column(Float, nullable=True)

    media_record: Mapped[MediaIntelligenceRecord] = relationship(
        "MediaIntelligenceRecord", back_populates="scenes"
    )
    shots: Mapped[list[MediaShot]] = relationship(
        "MediaShot", back_populates="scene", cascade="all, delete-orphan"
    )
    frames: Mapped[list[MediaFrame]] = relationship(
        "MediaFrame", back_populates="scene", cascade="all, delete-orphan"
    )


class MediaShot(Base, UUIDPKMixin, TimestampMixin):
    __tablename__ = "media_shots"

    media_record_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("media_intelligence_records.id", ondelete="CASCADE"), index=True
    )
    scene_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("media_scenes.id", ondelete="SET NULL"), nullable=True, index=True
    )
    rank: Mapped[int] = mapped_column(Integer, nullable=False)
    start_seconds: Mapped[float] = mapped_column(Float, nullable=False)
    end_seconds: Mapped[float] = mapped_column(Float, nullable=False)
    duration_seconds: Mapped[float] = mapped_column(Float, nullable=False)
    transition_type: Mapped[str | None] = mapped_column(String(32), nullable=True)
    confidence: Mapped[float | None] = mapped_column(Float, nullable=True)

    media_record: Mapped[MediaIntelligenceRecord] = relationship(
        "MediaIntelligenceRecord", back_populates="shots"
    )
    scene: Mapped[MediaScene | None] = relationship("MediaScene", back_populates="shots")


class MediaFrame(Base, UUIDPKMixin, TimestampMixin):
    __tablename__ = "media_frames"

    media_record_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("media_intelligence_records.id", ondelete="CASCADE"), index=True
    )
    scene_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("media_scenes.id", ondelete="SET NULL"), nullable=True, index=True
    )
    timestamp_seconds: Mapped[float] = mapped_column(Float, nullable=False)
    storage_path: Mapped[str] = mapped_column(String(1024), nullable=False)
    width: Mapped[int | None] = mapped_column(Integer, nullable=True)
    height: Mapped[int | None] = mapped_column(Integer, nullable=True)
    metadata_json: Mapped[str | None] = mapped_column(Text, nullable=True)

    media_record: Mapped[MediaIntelligenceRecord] = relationship(
        "MediaIntelligenceRecord", back_populates="frames"
    )
    scene: Mapped[MediaScene | None] = relationship("MediaScene", back_populates="frames")


class MediaEntity(Base, UUIDPKMixin, TimestampMixin):
    __tablename__ = "media_entities"

    media_record_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("media_intelligence_records.id", ondelete="CASCADE"), index=True
    )
    entity_type: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    label: Mapped[str] = mapped_column(String(255), nullable=False)
    timestamp_seconds: Mapped[float | None] = mapped_column(Float, nullable=True)
    confidence: Mapped[float | None] = mapped_column(Float, nullable=True)

    media_record: Mapped[MediaIntelligenceRecord] = relationship(
        "MediaIntelligenceRecord", back_populates="entities"
    )


class MediaActivity(Base, UUIDPKMixin, TimestampMixin):
    __tablename__ = "media_activities"

    media_record_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("media_intelligence_records.id", ondelete="CASCADE"), index=True
    )
    activity_type: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    start_seconds: Mapped[float] = mapped_column(Float, nullable=False)
    end_seconds: Mapped[float] = mapped_column(Float, nullable=False)
    confidence: Mapped[float | None] = mapped_column(Float, nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)

    media_record: Mapped[MediaIntelligenceRecord] = relationship(
        "MediaIntelligenceRecord", back_populates="activities"
    )


class MediaHighlight(Base, UUIDPKMixin, TimestampMixin):
    __tablename__ = "media_highlights"

    media_record_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("media_intelligence_records.id", ondelete="CASCADE"), index=True
    )
    start_seconds: Mapped[float] = mapped_column(Float, nullable=False)
    end_seconds: Mapped[float] = mapped_column(Float, nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    confidence: Mapped[float | None] = mapped_column(Float, nullable=True)

    media_record: Mapped[MediaIntelligenceRecord] = relationship(
        "MediaIntelligenceRecord", back_populates="highlights"
    )


class MediaOCR(Base, UUIDPKMixin, TimestampMixin):
    __tablename__ = "media_ocr"

    media_record_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("media_intelligence_records.id", ondelete="CASCADE"), index=True
    )
    detected_text: Mapped[str] = mapped_column(Text, nullable=False)
    timestamp_seconds: Mapped[float | None] = mapped_column(Float, nullable=True)
    confidence: Mapped[float | None] = mapped_column(Float, nullable=True)

    media_record: Mapped[MediaIntelligenceRecord] = relationship(
        "MediaIntelligenceRecord", back_populates="ocr_entries"
    )


class MediaSpeaker(Base, UUIDPKMixin, TimestampMixin):
    __tablename__ = "media_speakers"

    media_record_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("media_intelligence_records.id", ondelete="CASCADE"), index=True
    )
    speaker_label: Mapped[str] = mapped_column(String(64), nullable=False)
    start_seconds: Mapped[float] = mapped_column(Float, nullable=False)
    end_seconds: Mapped[float] = mapped_column(Float, nullable=False)
    segment_count: Mapped[int] = mapped_column(Integer, nullable=False, default=1)

    media_record: Mapped[MediaIntelligenceRecord] = relationship(
        "MediaIntelligenceRecord", back_populates="speakers"
    )


class MediaTimelineEntry(Base, UUIDPKMixin, TimestampMixin):
    __tablename__ = "media_timeline"

    media_record_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("media_intelligence_records.id", ondelete="CASCADE"), index=True
    )
    timestamp_seconds: Mapped[float] = mapped_column(Float, nullable=False, index=True)
    entry_type: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    title: Mapped[str | None] = mapped_column(String(255), nullable=True)
    content: Mapped[str | None] = mapped_column(Text, nullable=True)
    metadata_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    rank: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    media_record: Mapped[MediaIntelligenceRecord] = relationship(
        "MediaIntelligenceRecord", back_populates="timeline_entries"
    )


class MediaIntelligenceJob(Base, UUIDPKMixin, TimestampMixin):
    __tablename__ = "media_intelligence_jobs"

    media_record_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("media_intelligence_records.id", ondelete="CASCADE"), index=True
    )
    job_type: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    status: Mapped[str] = mapped_column(
        String(32), nullable=False, default=MediaIntelligenceStatus.PENDING.value, index=True
    )
    progress_percent: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)

    media_record: Mapped[MediaIntelligenceRecord] = relationship(
        "MediaIntelligenceRecord", back_populates="jobs"
    )
