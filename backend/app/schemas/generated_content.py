"""Generated content API schemas."""
from __future__ import annotations

import uuid
from typing import Literal

from pydantic import Field

from app.schemas.common import SchemaBase

ExportFormat = Literal["txt", "markdown", "docx"]


class ContentVersionResponse(SchemaBase):
    id: uuid.UUID
    version: str
    title: str | None
    content: str
    metadata_json: str | None


class GeneratedContentResponse(SchemaBase):
    id: uuid.UUID
    project_id: uuid.UUID
    knowledge_record_id: uuid.UUID | None = None
    content_type: str
    tone: str
    status: str
    progress_percent: int
    error_message: str | None
    versions: list[ContentVersionResponse] = Field(default_factory=list)


class GeneratedContentListResponse(SchemaBase):
    items: list[GeneratedContentResponse]
    total: int


class GenerateContentRequest(SchemaBase):
    project_id: uuid.UUID | None = None
    knowledge_record_id: uuid.UUID | None = None
    content_types: list[str] = Field(default_factory=lambda: ["social"])
    content_type: str | None = None
    prompt: str | None = None
    tone: str = "professional"
    background: bool = False


class RegenerateContentRequest(SchemaBase):
    content_id: uuid.UUID
    tone: str | None = None
    versions: list[str] | None = None
    prompt_override: str | None = None


class GenerateContentResponse(SchemaBase):
    items: list[GeneratedContentResponse]
    enqueued: bool = False
