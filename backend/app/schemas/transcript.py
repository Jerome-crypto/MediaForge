"""Transcript schemas."""
from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import Field

from app.schemas.common import SchemaBase


class TranscriptResponse(SchemaBase):
    id: UUID
    asset_id: UUID
    project_id: UUID
    language: str | None
    content: str | None
    word_count: int | None
    duration: float | None
    confidence_score: float | None
    status: str
    progress_percent: int
    error_message: str | None = None
    created_at: datetime
    updated_at: datetime


class TranscriptListResponse(SchemaBase):
    items: list[TranscriptResponse]
    total: int = Field(ge=0)
