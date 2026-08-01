"""Content intelligence schemas."""
from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import Field

from app.schemas.common import SchemaBase


class KeywordResponse(SchemaBase):
    id: UUID
    keyword: str
    rank: int
    score: float | None = None


class TopicResponse(SchemaBase):
    id: UUID
    topic: str
    is_primary: bool


class EntityMentionResponse(SchemaBase):
    id: UUID
    entity_type: str
    name: str
    context: str | None = None


class ContentIntelligenceResponse(SchemaBase):
    id: UUID
    asset_id: UUID
    project_id: UUID
    transcript_id: UUID
    summary: str | None
    sentiment: str | None
    content_type: str | None
    language: str | None
    estimated_read_time: int | None
    status: str
    generated_at: datetime
    keywords: list[KeywordResponse] = Field(default_factory=list)
    topics: list[TopicResponse] = Field(default_factory=list)
    entities: list[EntityMentionResponse] = Field(default_factory=list)


class ContentIntelligenceListResponse(SchemaBase):
    items: list[ContentIntelligenceResponse]
    total: int = Field(ge=0)
