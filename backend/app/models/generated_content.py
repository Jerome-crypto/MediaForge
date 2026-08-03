"""Content studio ORM models."""
from __future__ import annotations

import enum
import uuid
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, Integer, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPKMixin

if TYPE_CHECKING:
    from app.models.knowledge import KnowledgeRecord
    from app.models.project import Project


class StudioContentType(str, enum.Enum):
    FACEBOOK_POST = "facebook_post"
    LINKEDIN_POST = "linkedin_post"
    X_POST = "x_post"
    INSTAGRAM_CAPTION = "instagram_caption"
    BLOG_ARTICLE = "blog_article"
    IMPACT_STORY = "impact_story"
    DONOR_UPDATE = "donor_update"


class ContentTone(str, enum.Enum):
    PROFESSIONAL = "professional"
    INSPIRATIONAL = "inspirational"
    EDUCATIONAL = "educational"
    DOCUMENTARY = "documentary"
    CORPORATE = "corporate"
    COMMUNITY = "community"
    MOTIVATIONAL = "motivational"
    ADVOCACY = "advocacy"


class ContentVersionLabel(str, enum.Enum):
    SHORT = "short"
    MEDIUM = "medium"
    LONG = "long"


class GenerationStatus(str, enum.Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class GeneratedContent(Base, UUIDPKMixin, TimestampMixin):
    __tablename__ = "generated_content"

    project_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    knowledge_record_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("knowledge_records.id", ondelete="CASCADE"), nullable=True, index=True
    )
    content_type: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    tone: Mapped[str] = mapped_column(String(32), nullable=False, default=ContentTone.PROFESSIONAL.value)
    status: Mapped[str] = mapped_column(
        String(32), nullable=False, default=GenerationStatus.PENDING.value, index=True
    )
    progress_percent: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)

    project: Mapped[Project] = relationship("Project", back_populates="generated_content")
    knowledge_record: Mapped[KnowledgeRecord | None] = relationship(
        "KnowledgeRecord", back_populates="generated_content"
    )
    versions: Mapped[list[ContentVersion]] = relationship(
        "ContentVersion", back_populates="generated_content", cascade="all, delete-orphan"
    )
    generation_logs: Mapped[list[GenerationLog]] = relationship(
        "GenerationLog", back_populates="generated_content", cascade="all, delete-orphan"
    )
    narrations: Mapped[list["Narration"]] = relationship(
        "Narration", back_populates="generated_content"
    )


class ContentVersion(Base, UUIDPKMixin, TimestampMixin):
    __tablename__ = "content_versions"

    generated_content_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("generated_content.id", ondelete="CASCADE"), index=True
    )
    version: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    title: Mapped[str | None] = mapped_column(String(512), nullable=True)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    metadata_json: Mapped[str | None] = mapped_column(Text, nullable=True)

    generated_content: Mapped[GeneratedContent] = relationship(
        "GeneratedContent", back_populates="versions"
    )


class ContentTemplate(Base, UUIDPKMixin, TimestampMixin):
    __tablename__ = "content_templates"

    name: Mapped[str] = mapped_column(String(128), nullable=False, unique=True)
    content_type: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    prompt_file: Mapped[str] = mapped_column(String(128), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(nullable=False, default=True)


class GenerationLog(Base, UUIDPKMixin, TimestampMixin):
    __tablename__ = "generation_logs"

    knowledge_record_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("knowledge_records.id", ondelete="CASCADE"), index=True
    )
    generated_content_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("generated_content.id", ondelete="CASCADE"), nullable=True, index=True
    )
    job_type: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    idempotency_key: Mapped[str | None] = mapped_column(String(128), nullable=True, unique=True)
    status: Mapped[str] = mapped_column(
        String(32), nullable=False, default=GenerationStatus.PENDING.value, index=True
    )
    progress_percent: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)

    generated_content: Mapped[GeneratedContent | None] = relationship(
        "GeneratedContent", back_populates="generation_logs"
    )
    knowledge_record: Mapped[KnowledgeRecord] = relationship(
        "KnowledgeRecord", back_populates="generation_logs"
    )
