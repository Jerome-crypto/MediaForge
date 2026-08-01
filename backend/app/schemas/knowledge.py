"""Knowledge API schemas."""
from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import Field

from app.schemas.common import SchemaBase


class KnowledgeKeywordResponse(SchemaBase):
    id: UUID
    keyword: str
    rank: int
    score: float | None = None


class KnowledgeTopicResponse(SchemaBase):
    id: UUID
    topic: str
    is_primary: bool


class KnowledgeEntityResponse(SchemaBase):
    id: UUID
    entity_type: str
    name: str
    context: str | None = None


class KeyTakeawayResponse(SchemaBase):
    id: UUID
    takeaway: str
    rank: int


class InsightResponse(SchemaBase):
    id: UUID
    insight_type: str
    content: str
    rank: int


class QuoteResponse(SchemaBase):
    id: UUID
    quote_text: str
    speaker: str | None = None
    context: str | None = None
    rank: int


class AudienceProfileResponse(SchemaBase):
    audience_type: str


class ContentIntentResponse(SchemaBase):
    primary_intent: str


class KnowledgeRecordResponse(SchemaBase):
    id: UUID
    asset_id: UUID
    project_id: UUID
    transcript_id: UUID
    short_summary: str | None
    medium_summary: str | None
    detailed_summary: str | None
    sentiment: str | None
    content_type: str | None
    language: str | None
    complexity_level: str | None
    audience_level: str | None
    status: str
    progress_percent: int
    generated_at: datetime
    audience_profile: AudienceProfileResponse | None = None
    content_intent: ContentIntentResponse | None = None
    keywords: list[KnowledgeKeywordResponse] = Field(default_factory=list)
    topics: list[KnowledgeTopicResponse] = Field(default_factory=list)
    entities: list[KnowledgeEntityResponse] = Field(default_factory=list)
    key_takeaways: list[KeyTakeawayResponse] = Field(default_factory=list)
    insights: list[InsightResponse] = Field(default_factory=list)
    quotes: list[QuoteResponse] = Field(default_factory=list)


class KnowledgeListResponse(SchemaBase):
    items: list[KnowledgeRecordResponse]
    total: int = Field(ge=0)


class RegenerateRequest(SchemaBase):
    components: list[str] = Field(
        default_factory=lambda: ["summary"],
        description="Components to regenerate: summary, keywords, topics, entities, classification, insights",
    )
