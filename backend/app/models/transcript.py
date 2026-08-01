"""Transcript ORM model."""
from __future__ import annotations

import enum
import uuid
from typing import TYPE_CHECKING

from sqlalchemy import Float, ForeignKey, Integer, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPKMixin

if TYPE_CHECKING:
    from app.models.asset import Asset
    from app.models.content_intelligence import ContentIntelligence
    from app.models.knowledge import KnowledgeRecord
    from app.models.project import Project


class TranscriptStatus(str, enum.Enum):
    PENDING = "pending"
    EXTRACTING_AUDIO = "extracting_audio"
    TRANSCRIBING = "transcribing"
    COMPLETED = "completed"
    FAILED = "failed"


class Transcript(Base, UUIDPKMixin, TimestampMixin):
    __tablename__ = "transcripts"

    asset_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("assets.id", ondelete="CASCADE"), index=True
    )
    project_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    language: Mapped[str | None] = mapped_column(String(16), nullable=True)
    content: Mapped[str | None] = mapped_column(Text, nullable=True)
    word_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    duration: Mapped[float | None] = mapped_column(Float, nullable=True)
    confidence_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    status: Mapped[str] = mapped_column(
        String(32), nullable=False, default=TranscriptStatus.PENDING.value, index=True
    )
    progress_percent: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    text_storage_path: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    json_storage_path: Mapped[str | None] = mapped_column(String(1024), nullable=True)

    asset: Mapped[Asset] = relationship("Asset", back_populates="transcripts")
    project: Mapped[Project] = relationship("Project", back_populates="transcripts")
    intelligence: Mapped[ContentIntelligence | None] = relationship(
        "ContentIntelligence", back_populates="transcript", uselist=False
    )
    knowledge: Mapped[KnowledgeRecord | None] = relationship(
        "KnowledgeRecord", back_populates="transcript", uselist=False
    )
