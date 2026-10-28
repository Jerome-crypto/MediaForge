"""Podcast studio ORM models."""
from __future__ import annotations

import enum
import uuid
from typing import TYPE_CHECKING

from sqlalchemy import Float, ForeignKey, Integer, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPKMixin

if TYPE_CHECKING:
    from app.models.knowledge import KnowledgeRecord
    from app.models.project import Project
    from app.models.story import Story


class PodcastFormat(str, enum.Enum):
    INTERVIEW = "interview_podcast"
    SOLO = "solo_podcast"
    EDUCATIONAL = "educational_podcast"
    STORYTELLING = "storytelling_podcast"
    DOCUMENTARY = "documentary_podcast"
    COMMUNITY = "community_podcast"
    PANEL = "panel_discussion"


class PodcastAudience(str, enum.Enum):
    GENERAL = "general_audience"
    YOUTH = "youth"
    PROFESSIONALS = "professionals"
    DONORS = "donors"
    COMMUNITY = "community_members"
    STUDENTS = "students"
    FAITH_BASED = "faith_based"


class PodcastTemplate(str, enum.Enum):
    NGO = "ngo_podcast"
    COMMUNITY = "community_podcast"
    INTERVIEW = "interview_podcast"
    BUSINESS = "business_podcast"
    EDUCATIONAL = "educational_podcast"
    CHURCH = "church_podcast"
    RESEARCH = "research_podcast"
    STORYTELLING = "storytelling_podcast"


class PodcastStatus(str, enum.Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class Podcast(Base, UUIDPKMixin, TimestampMixin):
    __tablename__ = "podcasts"

    project_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    knowledge_record_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("knowledge_records.id", ondelete="CASCADE"), nullable=True, index=True
    )
    story_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("stories.id", ondelete="SET NULL"), nullable=True, index=True
    )
    podcast_format: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    audience: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    template_type: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    status: Mapped[str] = mapped_column(
        String(32), nullable=False, default=PodcastStatus.PENDING.value, index=True
    )
    progress_percent: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)

    project: Mapped[Project] = relationship("Project", back_populates="podcasts")
    knowledge_record: Mapped[KnowledgeRecord] = relationship(
        "KnowledgeRecord", back_populates="podcasts"
    )
    story: Mapped[Story | None] = relationship("Story", back_populates="podcasts")
    episode: Mapped[PodcastEpisode | None] = relationship(
        "PodcastEpisode", back_populates="podcast", uselist=False, cascade="all, delete-orphan"
    )
    scripts: Mapped[list[PodcastScript]] = relationship(
        "PodcastScript", back_populates="podcast", cascade="all, delete-orphan"
    )
    chapters: Mapped[list[PodcastChapter]] = relationship(
        "PodcastChapter", back_populates="podcast", cascade="all, delete-orphan"
    )
    show_notes: Mapped[list[PodcastShowNotes]] = relationship(
        "PodcastShowNotes", back_populates="podcast", cascade="all, delete-orphan"
    )
    scores: Mapped[list[PodcastScore]] = relationship(
        "PodcastScore", back_populates="podcast", cascade="all, delete-orphan"
    )
    narrations: Mapped[list["Narration"]] = relationship("Narration", back_populates="podcast")


class PodcastEpisode(Base, UUIDPKMixin, TimestampMixin):
    __tablename__ = "podcast_episodes"

    podcast_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("podcasts.id", ondelete="CASCADE"), unique=True, index=True
    )
    working_title: Mapped[str | None] = mapped_column(String(512), nullable=True)
    title_options_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    descriptions_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    key_takeaways_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    outline_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    interview_questions_json: Mapped[str | None] = mapped_column(Text, nullable=True)

    podcast: Mapped[Podcast] = relationship("Podcast", back_populates="episode")


class PodcastScript(Base, UUIDPKMixin, TimestampMixin):
    __tablename__ = "podcast_scripts"

    podcast_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("podcasts.id", ondelete="CASCADE"), index=True
    )
    script_type: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    metadata_json: Mapped[str | None] = mapped_column(Text, nullable=True)

    podcast: Mapped[Podcast] = relationship("Podcast", back_populates="scripts")


class PodcastChapter(Base, UUIDPKMixin, TimestampMixin):
    __tablename__ = "podcast_chapters"

    podcast_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("podcasts.id", ondelete="CASCADE"), index=True
    )
    timestamp_label: Mapped[str] = mapped_column(String(32), nullable=False)
    title: Mapped[str] = mapped_column(String(512), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    rank: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    podcast: Mapped[Podcast] = relationship("Podcast", back_populates="chapters")


class PodcastShowNotes(Base, UUIDPKMixin, TimestampMixin):
    __tablename__ = "podcast_show_notes"

    podcast_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("podcasts.id", ondelete="CASCADE"), index=True
    )
    content: Mapped[str] = mapped_column(Text, nullable=False)
    metadata_json: Mapped[str | None] = mapped_column(Text, nullable=True)

    podcast: Mapped[Podcast] = relationship("Podcast", back_populates="show_notes")


class PodcastScore(Base, UUIDPKMixin, TimestampMixin):
    __tablename__ = "podcast_scores"

    podcast_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("podcasts.id", ondelete="CASCADE"), index=True
    )
    structure: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    clarity: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    engagement: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    flow: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    audience_fit: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    overall_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0, index=True)
    analysis_notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    podcast: Mapped[Podcast] = relationship("Podcast", back_populates="scores")
