"""Content intelligence ORM models."""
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
    from app.models.transcript import Transcript


class IntelligenceStatus(str, enum.Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class ContentType(str, enum.Enum):
    INTERVIEW = "interview"
    PODCAST = "podcast"
    MEETING = "meeting"
    TRAINING = "training"
    PRESENTATION = "presentation"
    SERMON = "sermon"
    DOCUMENTARY = "documentary"
    REPORT = "report"
    MARKETING = "marketing"
    COMMUNITY_STORY = "community_story"
    OTHER = "other"


class EntityType(str, enum.Enum):
    PERSON = "person"
    ORGANIZATION = "organization"
    LOCATION = "location"
    PRODUCT = "product"
    EVENT = "event"


class ContentIntelligence(Base, UUIDPKMixin, TimestampMixin):
    __tablename__ = "content_intelligence"

    asset_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("assets.id", ondelete="CASCADE"), index=True
    )
    project_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    transcript_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("transcripts.id", ondelete="CASCADE"), unique=True
    )
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    sentiment: Mapped[str | None] = mapped_column(String(32), nullable=True)
    content_type: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    language: Mapped[str | None] = mapped_column(String(16), nullable=True)
    estimated_read_time: Mapped[int | None] = mapped_column(Integer, nullable=True)
    status: Mapped[str] = mapped_column(
        String(32), nullable=False, default=IntelligenceStatus.PENDING.value, index=True
    )
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    generated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )

    asset: Mapped[Asset] = relationship("Asset", back_populates="intelligence_records")
    project: Mapped[Project] = relationship("Project", back_populates="intelligence_records")
    transcript: Mapped[Transcript] = relationship("Transcript", back_populates="intelligence")
    keywords: Mapped[list[Keyword]] = relationship(
        "Keyword", back_populates="intelligence", cascade="all, delete-orphan"
    )
    topics: Mapped[list[Topic]] = relationship(
        "Topic", back_populates="intelligence", cascade="all, delete-orphan"
    )
    entity_mentions: Mapped[list[EntityMention]] = relationship(
        "EntityMention", back_populates="intelligence", cascade="all, delete-orphan"
    )


class Keyword(Base, UUIDPKMixin):
    __tablename__ = "keywords"

    content_intelligence_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("content_intelligence.id", ondelete="CASCADE"),
        index=True,
    )
    keyword: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    rank: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    score: Mapped[float | None] = mapped_column(Float, nullable=True)

    intelligence: Mapped[ContentIntelligence] = relationship(
        "ContentIntelligence", back_populates="keywords"
    )


class Topic(Base, UUIDPKMixin):
    __tablename__ = "topics"

    content_intelligence_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("content_intelligence.id", ondelete="CASCADE"),
        index=True,
    )
    topic: Mapped[str] = mapped_column(String(256), nullable=False, index=True)
    is_primary: Mapped[bool] = mapped_column(nullable=False, default=False)

    intelligence: Mapped[ContentIntelligence] = relationship(
        "ContentIntelligence", back_populates="topics"
    )


class EntityMention(Base, UUIDPKMixin):
    __tablename__ = "entity_mentions"

    content_intelligence_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("content_intelligence.id", ondelete="CASCADE"),
        index=True,
    )
    entity_type: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(256), nullable=False, index=True)
    context: Mapped[str | None] = mapped_column(String(512), nullable=True)

    intelligence: Mapped[ContentIntelligence] = relationship(
        "ContentIntelligence", back_populates="entity_mentions"
    )
