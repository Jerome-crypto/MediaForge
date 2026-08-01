"""Podcast domain types."""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(slots=True)
class PodcastChapterResult:
    timestamp_label: str
    title: str
    description: str | None = None
    rank: int = 0


@dataclass(slots=True)
class PodcastScriptResult:
    script_type: str
    content: str
    metadata: dict[str, object] = field(default_factory=dict)


@dataclass(slots=True)
class PodcastScoreResult:
    structure: float
    clarity: float
    engagement: float
    flow: float
    audience_fit: float
    overall_score: float
    analysis_notes: str | None = None


@dataclass(slots=True)
class PodcastGenerationResult:
    podcast_format: str
    audience: str
    template_type: str
    working_title: str | None = None
    title_options: dict[str, list[str]] = field(default_factory=dict)
    descriptions: dict[str, str] = field(default_factory=dict)
    key_takeaways: dict[str, list[str]] = field(default_factory=dict)
    outline: dict[str, object] = field(default_factory=dict)
    interview_questions: list[str] = field(default_factory=list)
    chapters: list[PodcastChapterResult] = field(default_factory=list)
    show_notes_content: str = ""
    show_notes_metadata: dict[str, object] = field(default_factory=dict)
    scripts: list[PodcastScriptResult] = field(default_factory=list)
    score: PodcastScoreResult | None = None
