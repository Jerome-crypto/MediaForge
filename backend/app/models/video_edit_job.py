"""VideoEditJob ORM model — tracks background AI editing jobs."""
from __future__ import annotations

import enum

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin, UUIDPKMixin


class EditJobStatus(str, enum.Enum):
    QUEUED = "queued"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class VideoEditJob(UUIDPKMixin, TimestampMixin, Base):
    __tablename__ = "video_edit_jobs"

    # Input
    asset_id: Mapped[sa.UUID] = mapped_column(sa.UUID(as_uuid=True), nullable=False, index=True)
    user_id: Mapped[sa.UUID] = mapped_column(sa.UUID(as_uuid=True), nullable=False, index=True)
    preset: Mapped[str] = mapped_column(sa.String(64), nullable=False)
    target_aspect_ratio: Mapped[str | None] = mapped_column(sa.String(8), nullable=True)
    remove_silences: Mapped[bool] = mapped_column(sa.Boolean, default=True, nullable=False)
    apply_bg_blur: Mapped[bool] = mapped_column(sa.Boolean, default=False, nullable=False)
    brand_caption_colour: Mapped[str | None] = mapped_column(sa.String(16), nullable=True)
    motion_graphics_json: Mapped[str | None] = mapped_column(sa.Text, nullable=True)
    music_mood: Mapped[str | None] = mapped_column(sa.String(32), nullable=True)

    # Status tracking
    status: Mapped[str] = mapped_column(
        sa.String(32), default=EditJobStatus.QUEUED.value, nullable=False
    )
    error_message: Mapped[str | None] = mapped_column(sa.Text, nullable=True)
    progress_percent: Mapped[int] = mapped_column(sa.Integer, default=0, nullable=False)

    # Output
    output_asset_id: Mapped[sa.UUID | None] = mapped_column(
        sa.UUID(as_uuid=True), nullable=True
    )
    processing_seconds: Mapped[float | None] = mapped_column(sa.Float, nullable=True)
    silences_removed: Mapped[int] = mapped_column(sa.Integer, default=0, nullable=False)
    captions_generated: Mapped[int] = mapped_column(sa.Integer, default=0, nullable=False)
    completed_at: Mapped[sa.DateTime | None] = mapped_column(sa.DateTime(timezone=True), nullable=True)
