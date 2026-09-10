"""Story API schemas."""
from __future__ import annotations

import uuid

from pydantic import Field

from app.schemas.common import SchemaBase


class StoryVersionResponse(SchemaBase):
    id: uuid.UUID
    version: str
    title: str | None
    content: str
    metadata_json: str | None


class StoryQuoteResponse(SchemaBase):
    id: uuid.UUID
    quote_type: str
    quote_text: str
    speaker: str | None
    rank: int


class StoryScoreResponse(SchemaBase):
    id: uuid.UUID
    clarity: float
    emotional_strength: float
    narrative_flow: float
    persuasiveness: float
    completeness: float
    overall_score: float
    analysis_notes: str | None


class StoryResponse(SchemaBase):
    id: uuid.UUID
    project_id: uuid.UUID
    knowledge_record_id: uuid.UUID | None = None
    story_type: str
    audience: str
    framework_type: str
    status: str
    progress_percent: int
    error_message: str | None
    arc_beginning: str | None
    arc_conflict: str | None
    arc_challenge: str | None
    arc_action: str | None
    arc_result: str | None
    arc_future_direction: str | None
    versions: list[StoryVersionResponse] = Field(default_factory=list)
    quotes: list[StoryQuoteResponse] = Field(default_factory=list)
    scores: list[StoryScoreResponse] = Field(default_factory=list)


class StoryListResponse(SchemaBase):
    items: list[StoryResponse]
    total: int


class GenerateStoryRequest(SchemaBase):
    project_id: uuid.UUID | None = None
    knowledge_record_id: uuid.UUID | None = None
    story_types: list[str] = Field(default_factory=lambda: ["impact_story"])
    audience: str = "general"
    prompt: str | None = None
    supplemental_text: str | None = None
    background: bool = False
    framework_type: str | None = None


class GenerateStoryResponse(SchemaBase):
    items: list[StoryResponse]
    enqueued: bool = False


class RegenerateStoryRequest(SchemaBase):
    story_id: uuid.UUID
    audience: str | None = None
    framework_type: str | None = None
    versions: list[str] | None = None
