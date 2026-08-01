"""Knowledge layer ORM models."""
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
    from app.models.generated_content import GeneratedContent, GenerationLog
    from app.models.podcast import Podcast
    from app.models.project import Project
    from app.models.story import Story
    from app.models.transcript import Transcript


class KnowledgeStatus(str, enum.Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class KnowledgeRecord(Base, UUIDPKMixin, TimestampMixin):
    __tablename__ = "knowledge_records"

    asset_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("assets.id", ondelete="CASCADE"), index=True
    )
    project_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    transcript_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("transcripts.id", ondelete="CASCADE"), unique=True
    )
    short_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    medium_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    detailed_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    sentiment: Mapped[str | None] = mapped_column(String(32), nullable=True)
    content_type: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    language: Mapped[str | None] = mapped_column(String(16), nullable=True)
    complexity_level: Mapped[str | None] = mapped_column(String(32), nullable=True)
    audience_level: Mapped[str | None] = mapped_column(String(32), nullable=True)
    status: Mapped[str] = mapped_column(
        String(32), nullable=False, default=KnowledgeStatus.PENDING.value, index=True
    )
    progress_percent: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    generated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )

    asset: Mapped[Asset] = relationship("Asset", back_populates="knowledge_records")
    project: Mapped[Project] = relationship("Project", back_populates="knowledge_records")
    transcript: Mapped[Transcript] = relationship("Transcript", back_populates="knowledge")
    audience_profile: Mapped[AudienceProfile | None] = relationship(
        "AudienceProfile", back_populates="knowledge", uselist=False, cascade="all, delete-orphan"
    )
    content_intent_record: Mapped[ContentIntentRecord | None] = relationship(
        "ContentIntentRecord", back_populates="knowledge", uselist=False, cascade="all, delete-orphan"
    )
    keywords: Mapped[list[KnowledgeKeyword]] = relationship(
        "KnowledgeKeyword", back_populates="knowledge", cascade="all, delete-orphan"
    )
    topics: Mapped[list[KnowledgeTopic]] = relationship(
        "KnowledgeTopic", back_populates="knowledge", cascade="all, delete-orphan"
    )
    entities: Mapped[list[KnowledgeEntity]] = relationship(
        "KnowledgeEntity", back_populates="knowledge", cascade="all, delete-orphan"
    )
    key_takeaways: Mapped[list[KeyTakeaway]] = relationship(
        "KeyTakeaway", back_populates="knowledge", cascade="all, delete-orphan"
    )
    insights: Mapped[list[Insight]] = relationship(
        "Insight", back_populates="knowledge", cascade="all, delete-orphan"
    )
    quotes: Mapped[list[Quote]] = relationship(
        "Quote", back_populates="knowledge", cascade="all, delete-orphan"
    )
    generated_content: Mapped[list[GeneratedContent]] = relationship(
        "GeneratedContent", back_populates="knowledge_record", cascade="all, delete-orphan"
    )
    generation_logs: Mapped[list[GenerationLog]] = relationship(
        "GenerationLog", back_populates="knowledge_record", cascade="all, delete-orphan"
    )
    stories: Mapped[list[Story]] = relationship(
        "Story", back_populates="knowledge_record", cascade="all, delete-orphan"
    )
    podcasts: Mapped[list[Podcast]] = relationship(
        "Podcast", back_populates="knowledge_record", cascade="all, delete-orphan"
    )


class AudienceProfile(Base, UUIDPKMixin):
    __tablename__ = "audience_profiles"

    knowledge_record_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("knowledge_records.id", ondelete="CASCADE"),
        unique=True,
        index=True,
    )
    audience_type: Mapped[str] = mapped_column(String(32), nullable=False, index=True)

    knowledge: Mapped[KnowledgeRecord] = relationship(
        "KnowledgeRecord", back_populates="audience_profile"
    )


class ContentIntentRecord(Base, UUIDPKMixin):
    __tablename__ = "content_intents"

    knowledge_record_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("knowledge_records.id", ondelete="CASCADE"),
        unique=True,
        index=True,
    )
    primary_intent: Mapped[str] = mapped_column(String(32), nullable=False, index=True)

    knowledge: Mapped[KnowledgeRecord] = relationship(
        "KnowledgeRecord", back_populates="content_intent_record"
    )


class KnowledgeKeyword(Base, UUIDPKMixin):
    __tablename__ = "knowledge_keywords"

    knowledge_record_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("knowledge_records.id", ondelete="CASCADE"), index=True
    )
    keyword: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    rank: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    score: Mapped[float | None] = mapped_column(Float, nullable=True)

    knowledge: Mapped[KnowledgeRecord] = relationship(
        "KnowledgeRecord", back_populates="keywords"
    )


class KnowledgeTopic(Base, UUIDPKMixin):
    __tablename__ = "knowledge_topics"

    knowledge_record_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("knowledge_records.id", ondelete="CASCADE"), index=True
    )
    topic: Mapped[str] = mapped_column(String(256), nullable=False, index=True)
    is_primary: Mapped[bool] = mapped_column(nullable=False, default=False)

    knowledge: Mapped[KnowledgeRecord] = relationship(
        "KnowledgeRecord", back_populates="topics"
    )


class KnowledgeEntity(Base, UUIDPKMixin):
    __tablename__ = "knowledge_entities"

    knowledge_record_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("knowledge_records.id", ondelete="CASCADE"), index=True
    )
    entity_type: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(256), nullable=False, index=True)
    context: Mapped[str | None] = mapped_column(String(512), nullable=True)

    knowledge: Mapped[KnowledgeRecord] = relationship(
        "KnowledgeRecord", back_populates="entities"
    )


class KeyTakeaway(Base, UUIDPKMixin):
    __tablename__ = "key_takeaways"

    knowledge_record_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("knowledge_records.id", ondelete="CASCADE"), index=True
    )
    takeaway: Mapped[str] = mapped_column(Text, nullable=False)
    rank: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    knowledge: Mapped[KnowledgeRecord] = relationship(
        "KnowledgeRecord", back_populates="key_takeaways"
    )


class Insight(Base, UUIDPKMixin):
    __tablename__ = "insights"

    knowledge_record_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("knowledge_records.id", ondelete="CASCADE"), index=True
    )
    insight_type: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    rank: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    knowledge: Mapped[KnowledgeRecord] = relationship(
        "KnowledgeRecord", back_populates="insights"
    )


class Quote(Base, UUIDPKMixin):
    __tablename__ = "quotes"

    knowledge_record_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("knowledge_records.id", ondelete="CASCADE"), index=True
    )
    quote_text: Mapped[str] = mapped_column(Text, nullable=False)
    speaker: Mapped[str | None] = mapped_column(String(256), nullable=True)
    context: Mapped[str | None] = mapped_column(String(512), nullable=True)
    rank: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    knowledge: Mapped[KnowledgeRecord] = relationship(
        "KnowledgeRecord", back_populates="quotes"
    )
