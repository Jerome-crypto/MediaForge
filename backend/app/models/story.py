"""Storytelling studio ORM models."""
from __future__ import annotations

import enum
import uuid
from typing import TYPE_CHECKING

from sqlalchemy import Float, ForeignKey, Integer, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPKMixin

if TYPE_CHECKING:
    from app.models.knowledge import KnowledgeRecord
    from app.models.podcast import Podcast
    from app.models.project import Project
    from app.models.video import VideoProject


class StoryType(str, enum.Enum):
    IMPACT_STORY = "impact_story"
    SUCCESS_STORY = "success_story"
    CASE_STUDY = "case_study"
    HUMAN_INTEREST = "human_interest"
    TESTIMONIAL = "testimonial"


class StoryFrameworkType(str, enum.Enum):
    CHALLENGE_ACTION_IMPACT = "challenge_action_impact"
    PROBLEM_SOLUTION_OUTCOME = "problem_solution_outcome"
    BEFORE_DURING_AFTER = "before_during_after"
    HERO_JOURNEY = "hero_journey"
    COMMUNITY_TRANSFORMATION = "community_transformation"
    EDUCATIONAL_JOURNEY = "educational_journey"


class StoryAudience(str, enum.Enum):
    DONORS = "donors"
    COMMUNITY_MEMBERS = "community_members"
    PARTNERS = "partners"
    SOCIAL_MEDIA = "social_media"
    WEBSITE_VISITORS = "website_visitors"
    GOVERNMENT_STAKEHOLDERS = "government_stakeholders"


class StoryVersionLabel(str, enum.Enum):
    SHORT = "short"
    MEDIUM = "medium"
    LONG = "long"
    EXECUTIVE_SUMMARY = "executive_summary"


class StoryStatus(str, enum.Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class Story(Base, UUIDPKMixin, TimestampMixin):
    __tablename__ = "stories"

    project_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    knowledge_record_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("knowledge_records.id", ondelete="CASCADE"), nullable=True, index=True
    )
    story_type: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    audience: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    framework_type: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    status: Mapped[str] = mapped_column(
        String(32), nullable=False, default=StoryStatus.PENDING.value, index=True
    )
    progress_percent: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    arc_beginning: Mapped[str | None] = mapped_column(Text, nullable=True)
    arc_conflict: Mapped[str | None] = mapped_column(Text, nullable=True)
    arc_challenge: Mapped[str | None] = mapped_column(Text, nullable=True)
    arc_action: Mapped[str | None] = mapped_column(Text, nullable=True)
    arc_result: Mapped[str | None] = mapped_column(Text, nullable=True)
    arc_future_direction: Mapped[str | None] = mapped_column(Text, nullable=True)

    project: Mapped[Project] = relationship("Project", back_populates="stories")
    knowledge_record: Mapped[KnowledgeRecord] = relationship(
        "KnowledgeRecord", back_populates="stories"
    )
    versions: Mapped[list[StoryVersion]] = relationship(
        "StoryVersion", back_populates="story", cascade="all, delete-orphan"
    )
    quotes: Mapped[list[StoryQuote]] = relationship(
        "StoryQuote", back_populates="story", cascade="all, delete-orphan"
    )
    scores: Mapped[list[StoryScore]] = relationship(
        "StoryScore", back_populates="story", cascade="all, delete-orphan"
    )
    podcasts: Mapped[list[Podcast]] = relationship("Podcast", back_populates="story")
    narrations: Mapped[list["Narration"]] = relationship("Narration", back_populates="story")
    video_projects: Mapped[list["VideoProject"]] = relationship("VideoProject", back_populates="story")


class StoryVersion(Base, UUIDPKMixin, TimestampMixin):
    __tablename__ = "story_versions"

    story_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("stories.id", ondelete="CASCADE"), index=True
    )
    version: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    title: Mapped[str | None] = mapped_column(String(512), nullable=True)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    metadata_json: Mapped[str | None] = mapped_column(Text, nullable=True)

    story: Mapped[Story] = relationship("Story", back_populates="versions")


class StoryFramework(Base, UUIDPKMixin, TimestampMixin):
    __tablename__ = "story_frameworks"

    name: Mapped[str] = mapped_column(String(128), nullable=False, unique=True)
    framework_type: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    template_text: Mapped[str] = mapped_column(Text, nullable=False)
    is_active: Mapped[bool] = mapped_column(nullable=False, default=True)


class StoryQuote(Base, UUIDPKMixin, TimestampMixin):
    __tablename__ = "story_quotes"

    story_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("stories.id", ondelete="CASCADE"), index=True
    )
    quote_type: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    quote_text: Mapped[str] = mapped_column(Text, nullable=False)
    speaker: Mapped[str | None] = mapped_column(String(256), nullable=True)
    rank: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    story: Mapped[Story] = relationship("Story", back_populates="quotes")


class StoryScore(Base, UUIDPKMixin, TimestampMixin):
    __tablename__ = "story_scores"

    story_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("stories.id", ondelete="CASCADE"), index=True
    )
    clarity: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    emotional_strength: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    narrative_flow: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    persuasiveness: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    completeness: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    overall_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0, index=True)
    analysis_notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    story: Mapped[Story] = relationship("Story", back_populates="scores")
