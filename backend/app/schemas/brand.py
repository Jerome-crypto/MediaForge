"""Brand profiles schemas."""
from __future__ import annotations

import uuid
from pydantic import Field

from app.schemas.common import SchemaBase


class BrandProfileCreate(SchemaBase):
    name: str = Field(..., min_length=1, max_length=255)
    tagline: str | None = Field(None, max_length=512)
    tone_of_voice: str = Field("Inspirational & Engaging", max_length=128)
    primary_color: str = Field("#15803D", max_length=16)
    secondary_color: str = Field("#FACC15", max_length=16)
    hashtags: str | None = Field(None, max_length=512)
    guidelines: str | None = None
    intro_text: str | None = None
    outro_text: str | None = None
    is_default: bool = True


class BrandProfileUpdate(SchemaBase):
    name: str | None = None
    tagline: str | None = None
    tone_of_voice: str | None = None
    primary_color: str | None = None
    secondary_color: str | None = None
    hashtags: str | None = None
    guidelines: str | None = None
    intro_text: str | None = None
    outro_text: str | None = None
    is_default: bool | None = None


class BrandProfileResponse(SchemaBase):
    id: uuid.UUID
    user_id: uuid.UUID
    name: str
    tagline: str | None = None
    tone_of_voice: str
    primary_color: str
    secondary_color: str
    hashtags: str | None = None
    guidelines: str | None = None
    intro_text: str | None = None
    outro_text: str | None = None
    logo_storage_path: str | None = None
    logo_url: str | None = None
    is_default: bool
