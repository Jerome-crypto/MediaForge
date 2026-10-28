"""Translation schemas."""
from __future__ import annotations

import uuid
from pydantic import Field

from app.schemas.common import SchemaBase


class TranslateContentRequest(SchemaBase):
    target_language: str = Field(
        ...,
        description="Target language code, e.g. 'sw', 'fr', 'rw', 'lg', 'am', 'yo', 'ar', 'es'",
    )
    style: str | None = Field(
        None,
        description="Translation tone/style: 'natural_conversational', 'formal_broadcast', 'poetic'",
    )
    custom_instructions: str | None = Field(
        None,
        description="Optional additional translator guidelines",
    )


class TranslateTextRequest(SchemaBase):
    text: str = Field(..., min_length=1, description="Raw text to translate")
    target_language: str = Field(..., description="Target language code")
    project_id: uuid.UUID | None = None
    content_type: str = Field("general", description="Content type: 'script', 'social', 'article'")


class TranslationResponse(SchemaBase):
    id: uuid.UUID | None = None
    generated_content_id: uuid.UUID | None = None
    target_language: str
    language_name: str
    original_text: str
    translated_text: str
    word_count: int
