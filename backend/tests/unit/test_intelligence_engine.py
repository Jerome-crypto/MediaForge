"""Unit tests for content intelligence engine."""
from __future__ import annotations

from app.ai.llm.intelligence import ContentIntelligenceEngine
from app.ai.llm.provider import (
    IntelligenceAnalysis,
    IntelligenceEntity,
    IntelligenceTopic,
)


class _FakeLLM:
    def analyze_transcript(self, transcript: str, *, language: str | None = None) -> IntelligenceAnalysis:
        return IntelligenceAnalysis(
            summary="A podcast about entrepreneurship.",
            keywords=["entrepreneurship", "business", "startup", "marketing", "funding"],
            topics=[
                IntelligenceTopic(name="Business Development", is_primary=True),
                IntelligenceTopic(name="Youth Entrepreneurship", is_primary=False),
            ],
            entities=[
                IntelligenceEntity(entity_type="person", name="Jane Doe", context="host"),
                IntelligenceEntity(entity_type="organization", name="Startup Hub", context=None),
            ],
            sentiment="positive",
            content_type="podcast",
            language="en",
        )


def test_analyze_returns_structured_metadata() -> None:
    engine = ContentIntelligenceEngine(llm=_FakeLLM())
    result = engine.analyze("Podcast about entrepreneurship and startups.")
    assert result.summary
    assert len(result.keywords) == 5
    assert result.topics[0].is_primary
    assert result.entities[0].entity_type == "person"


def test_estimate_read_time() -> None:
    assert ContentIntelligenceEngine.estimate_read_time(400) == 2
    assert ContentIntelligenceEngine.estimate_read_time(50) == 1
