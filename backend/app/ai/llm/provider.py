"""Backward-compatible LLM provider — delegates to Sprint 3 knowledge layer."""
from __future__ import annotations

from dataclasses import dataclass

from app.ai.knowledge.schemas import KnowledgeProfile
from app.ai.knowledge.service import KnowledgeGenerationService


@dataclass(slots=True)
class IntelligenceTopic:
    name: str
    is_primary: bool


@dataclass(slots=True)
class IntelligenceEntity:
    entity_type: str
    name: str
    context: str | None = None


@dataclass(slots=True)
class IntelligenceAnalysis:
    summary: str
    keywords: list[str]
    topics: list[IntelligenceTopic]
    entities: list[IntelligenceEntity]
    sentiment: str
    content_type: str
    language: str


class OllamaLLMProvider:
    """Legacy adapter wrapping KnowledgeGenerationService."""

    def __init__(self) -> None:
        self._service = KnowledgeGenerationService()

    def analyze_transcript(
        self, transcript: str, *, language: str | None = None
    ) -> IntelligenceAnalysis:
        profile = self._service.generate_full(transcript, language=language)
        return _profile_to_legacy(profile)


def get_llm_provider() -> OllamaLLMProvider:
    return OllamaLLMProvider()


def _profile_to_legacy(profile: KnowledgeProfile) -> IntelligenceAnalysis:
    return IntelligenceAnalysis(
        summary=profile.medium_summary or profile.short_summary,
        keywords=profile.keywords,
        topics=[
            IntelligenceTopic(name=t.name, is_primary=t.is_primary) for t in profile.topics
        ],
        entities=[
            IntelligenceEntity(entity_type=e.entity_type, name=e.name, context=e.context)
            for e in profile.entities
        ],
        sentiment=profile.sentiment,
        content_type=profile.content_type,
        language=profile.language,
    )
