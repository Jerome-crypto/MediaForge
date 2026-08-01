"""Knowledge generation domain types."""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(slots=True)
class KnowledgeTopic:
    name: str
    is_primary: bool = False


@dataclass(slots=True)
class KnowledgeEntity:
    entity_type: str
    name: str
    context: str | None = None


@dataclass(slots=True)
class KnowledgeQuote:
    text: str
    speaker: str | None = None
    context: str | None = None


@dataclass(slots=True)
class KnowledgeProfile:
    short_summary: str
    medium_summary: str
    detailed_summary: str
    keywords: list[str] = field(default_factory=list)
    topics: list[KnowledgeTopic] = field(default_factory=list)
    entities: list[KnowledgeEntity] = field(default_factory=list)
    sentiment: str = "neutral"
    content_type: str = "other"
    language: str = "en"
    audience_type: str = "general"
    content_intent: str = "inform"
    complexity_level: str = "intermediate"
    audience_level: str = "intermediate"
    key_takeaways: list[str] = field(default_factory=list)
    frequently_mentioned_ideas: list[str] = field(default_factory=list)
    important_quotes: list[KnowledgeQuote] = field(default_factory=list)
    action_items: list[str] = field(default_factory=list)
    recommendations: list[str] = field(default_factory=list)
