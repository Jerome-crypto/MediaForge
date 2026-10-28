"""Podcast API schemas."""
from __future__ import annotations

import uuid

from pydantic import Field

from app.schemas.common import SchemaBase


class PodcastChapterResponse(SchemaBase):
    id: uuid.UUID
    timestamp_label: str
    title: str
    description: str | None
    rank: int


class PodcastScriptResponse(SchemaBase):
    id: uuid.UUID
    script_type: str
    content: str
    metadata_json: str | None


class PodcastShowNotesResponse(SchemaBase):
    id: uuid.UUID
    content: str
    metadata_json: str | None


class PodcastScoreResponse(SchemaBase):
    id: uuid.UUID
    structure: float
    clarity: float
    engagement: float
    flow: float
    audience_fit: float
    overall_score: float
    analysis_notes: str | None


class PodcastEpisodeResponse(SchemaBase):
    id: uuid.UUID
    working_title: str | None
    title_options_json: str | None
    descriptions_json: str | None
    key_takeaways_json: str | None
    outline_json: str | None
    interview_questions_json: str | None


class PodcastResponse(SchemaBase):
    id: uuid.UUID
    project_id: uuid.UUID
    knowledge_record_id: uuid.UUID
    story_id: uuid.UUID | None
    podcast_format: str
    audience: str
    template_type: str
    status: str
    progress_percent: int
    error_message: str | None
    episode: PodcastEpisodeResponse | None = None
    scripts: list[PodcastScriptResponse] = Field(default_factory=list)
    chapters: list[PodcastChapterResponse] = Field(default_factory=list)
    show_notes: list[PodcastShowNotesResponse] = Field(default_factory=list)
    scores: list[PodcastScoreResponse] = Field(default_factory=list)


class PodcastListResponse(SchemaBase):
    items: list[PodcastResponse]
    total: int


class GeneratePodcastRequest(SchemaBase):
    knowledge_record_id: uuid.UUID | None = None
    project_id: uuid.UUID | None = None
    story_id: uuid.UUID | None = None
    podcast_format: str = "interview_podcast"
    audience: str = "general_audience"
    template_type: str = "ngo_podcast"
    supplemental_text: str | None = None
    background: bool = True


class GeneratePodcastResponse(SchemaBase):
    items: list[PodcastResponse]
    enqueued: bool = False


class RegeneratePodcastRequest(SchemaBase):
    podcast_id: uuid.UUID
    audience: str | None = None
    podcast_format: str | None = None
    template_type: str | None = None


class GeneratePodcastAudioRequest(SchemaBase):
    """Request to synthesize a podcast script into a multi-voice audio episode."""
    podcast_id: uuid.UUID
    voice_overrides: dict[str, str] | None = Field(
        default=None,
        description="Optional speaker→voice_id overrides, e.g. {'host 1': 'en-US-GuyNeural'}",
    )


class PodcastAudioResponse(SchemaBase):
    """Response containing the synthesized podcast audio episode info."""
    podcast_id: uuid.UUID
    storage_path: str
    download_url: str
    duration_seconds: float
    file_size: int
    format: str = "mp3"
    segments_rendered: int = 0
