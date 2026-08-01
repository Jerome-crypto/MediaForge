"""Project ORM model."""
from __future__ import annotations

import enum
import uuid
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPKMixin

if TYPE_CHECKING:
    from app.models.asset import Asset
    from app.models.content_intelligence import ContentIntelligence
    from app.models.generated_content import GeneratedContent
    from app.models.knowledge import KnowledgeRecord
    from app.models.media_intelligence import MediaIntelligenceRecord
    from app.models.podcast import Podcast
    from app.models.story import Story
    from app.models.transcript import Transcript
    from app.models.user import User
    from app.models.video import VideoProject
    from app.models.voice import Narration


class ProjectStatus(str, enum.Enum):
    ACTIVE = "active"
    ARCHIVED = "archived"


class Project(Base, UUIDPKMixin, TimestampMixin):
    __tablename__ = "projects"

    owner_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(
        String(32), nullable=False, default=ProjectStatus.ACTIVE.value
    )

    owner: Mapped[User] = relationship("User", back_populates="projects")
    assets: Mapped[list[Asset]] = relationship(
        "Asset", back_populates="project", cascade="all, delete-orphan"
    )
    transcripts: Mapped[list[Transcript]] = relationship(
        "Transcript", back_populates="project", cascade="all, delete-orphan"
    )
    intelligence_records: Mapped[list[ContentIntelligence]] = relationship(
        "ContentIntelligence", back_populates="project", cascade="all, delete-orphan"
    )
    knowledge_records: Mapped[list[KnowledgeRecord]] = relationship(
        "KnowledgeRecord", back_populates="project", cascade="all, delete-orphan"
    )
    generated_content: Mapped[list[GeneratedContent]] = relationship(
        "GeneratedContent", back_populates="project", cascade="all, delete-orphan"
    )
    stories: Mapped[list[Story]] = relationship(
        "Story", back_populates="project", cascade="all, delete-orphan"
    )
    podcasts: Mapped[list[Podcast]] = relationship(
        "Podcast", back_populates="project", cascade="all, delete-orphan"
    )
    narrations: Mapped[list[Narration]] = relationship(
        "Narration", back_populates="project", cascade="all, delete-orphan"
    )
    video_projects: Mapped[list["VideoProject"]] = relationship(
        "VideoProject", back_populates="project", cascade="all, delete-orphan"
    )
    media_intelligence_records: Mapped[list["MediaIntelligenceRecord"]] = relationship(
        "MediaIntelligenceRecord", back_populates="project", cascade="all, delete-orphan"
    )
