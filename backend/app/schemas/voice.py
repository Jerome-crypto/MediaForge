"""Voice studio API schemas."""
from __future__ import annotations

import uuid

from pydantic import Field

from app.schemas.common import SchemaBase


class VoiceResponse(SchemaBase):
    id: uuid.UUID
    name: str
    language: str
    gender: str | None
    description: str | None
    engine: str
    engine_voice_id: str
    profile_type: str
    sample_path: str | None
    status: str
    preview_url: str | None = None


class VoiceListResponse(SchemaBase):
    items: list[VoiceResponse]
    total: int


class AudioAssetResponse(SchemaBase):
    id: uuid.UUID
    format: str
    storage_path: str
    duration_seconds: float | None
    file_size: int
    content_type: str
    download_url: str | None = None


class NarrationJobResponse(SchemaBase):
    id: uuid.UUID
    job_type: str
    status: str
    progress_percent: int
    error_message: str | None


class NarrationResponse(SchemaBase):
    id: uuid.UUID
    project_id: uuid.UUID
    voice_id: uuid.UUID
    source_type: str
    narration_style: str
    source_text: str | None
    story_id: uuid.UUID | None
    podcast_id: uuid.UUID | None
    generated_content_id: uuid.UUID | None
    status: str
    progress_percent: int
    error_message: str | None
    # Flat convenience field — avoids nested lookup on the frontend
    voice_name: str | None = None
    voice: VoiceResponse | None = None
    audio_assets: list[AudioAssetResponse] = Field(default_factory=list)
    jobs: list[NarrationJobResponse] = Field(default_factory=list)


class NarrationListResponse(SchemaBase):
    items: list[NarrationResponse]
    total: int


class GenerateNarrationRequest(SchemaBase):
    project_id: uuid.UUID
    voice_id: uuid.UUID
    source_type: str
    narration_style: str = "normal"
    story_id: uuid.UUID | None = None
    podcast_id: uuid.UUID | None = None
    generated_content_id: uuid.UUID | None = None
    custom_text: str | None = None
    output_formats: list[str] = Field(default_factory=lambda: ["wav", "mp3"])
    background: bool = True


class GenerateNarrationResponse(SchemaBase):
    item: NarrationResponse
    enqueued: bool = False


class VoicePreviewResponse(SchemaBase):
    voice: VoiceResponse
    preview_url: str
    duration_seconds: float


class CreateCustomVoiceRequest(SchemaBase):
    name: str
    language: str = "English"
    gender: str = "Male"
    description: str = "Custom voice profile"
    engine: str = "piper"
    tone: str | None = None

