"""Storytelling domain types."""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(slots=True)
class StoryVersionResult:
    version: str
    title: str | None
    content: str
    metadata: dict[str, object] = field(default_factory=dict)


@dataclass(slots=True)
class StoryQuoteResult:
    quote_type: str
    quote_text: str
    speaker: str | None = None
    rank: int = 0


@dataclass(slots=True)
class StoryScoreResult:
    clarity: float
    emotional_strength: float
    narrative_flow: float
    persuasiveness: float
    completeness: float
    overall_score: float
    analysis_notes: str | None = None


@dataclass(slots=True)
class StoryGenerationResult:
    story_type: str
    audience: str
    framework_type: str
    arc_beginning: str | None = None
    arc_conflict: str | None = None
    arc_challenge: str | None = None
    arc_action: str | None = None
    arc_result: str | None = None
    arc_future_direction: str | None = None
    versions: list[StoryVersionResult] = field(default_factory=list)
    quotes: list[StoryQuoteResult] = field(default_factory=list)
    score: StoryScoreResult | None = None
