"""Asset ORM model."""
from __future__ import annotations

import enum
import uuid
from typing import TYPE_CHECKING

from sqlalchemy import BigInteger, ForeignKey, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPKMixin

if TYPE_CHECKING:
    from app.models.content_intelligence import ContentIntelligence
    from app.models.knowledge import KnowledgeRecord
    from app.models.media_intelligence import MediaIntelligenceRecord
    from app.models.project import Project
    from app.models.transcript import Transcript


class AssetType(str, enum.Enum):
    VIDEO = "video"
    AUDIO = "audio"
    IMAGE = "image"
    DOCUMENT = "document"


class Asset(Base, UUIDPKMixin, TimestampMixin):
    __tablename__ = "assets"

    project_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    file_name: Mapped[str] = mapped_column(String(512), nullable=False)
    original_filename: Mapped[str] = mapped_column(String(512), nullable=False)
    file_type: Mapped[str] = mapped_column(String(32), nullable=False)
    mime_type: Mapped[str] = mapped_column(String(128), nullable=False)
    storage_path: Mapped[str] = mapped_column(String(1024), nullable=False)
    size: Mapped[int] = mapped_column(BigInteger, nullable=False)
    extracted_audio_path: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    processing_status: Mapped[str | None] = mapped_column(String(32), nullable=True, index=True)

    project: Mapped[Project] = relationship("Project", back_populates="assets")
    transcripts: Mapped[list[Transcript]] = relationship(
        "Transcript", back_populates="asset", cascade="all, delete-orphan"
    )
    intelligence_records: Mapped[list[ContentIntelligence]] = relationship(
        "ContentIntelligence", back_populates="asset", cascade="all, delete-orphan"
    )
    knowledge_records: Mapped[list[KnowledgeRecord]] = relationship(
        "KnowledgeRecord", back_populates="asset", cascade="all, delete-orphan"
    )
    media_intelligence: Mapped["MediaIntelligenceRecord | None"] = relationship(
        "MediaIntelligenceRecord", back_populates="asset", uselist=False, cascade="all, delete-orphan"
    )
