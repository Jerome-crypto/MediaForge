"""Unit tests for legacy Ollama LLM provider adapter."""
from __future__ import annotations

import json
from unittest.mock import patch

from app.ai.llm.provider import OllamaLLMProvider


@patch("app.ai.llm.provider.KnowledgeGenerationService.generate_full")
def test_legacy_analyze_transcript(mock_generate) -> None:
    from app.ai.knowledge.schemas import KnowledgeEntity, KnowledgeProfile, KnowledgeTopic

    mock_generate.return_value = KnowledgeProfile(
        short_summary="Short.",
        medium_summary="Test summary",
        detailed_summary="Detailed.",
        keywords=["alpha", "beta"],
        topics=[KnowledgeTopic(name="Topic A", is_primary=True)],
        entities=[KnowledgeEntity(entity_type="person", name="Alice", context="speaker")],
        sentiment="neutral",
        content_type="meeting",
        language="en",
    )
    result = OllamaLLMProvider().analyze_transcript("some transcript", language="en")
    assert result.summary == "Test summary"
    assert result.keywords == ["alpha", "beta"]
    assert result.topics[0].name == "Topic A"
    assert result.entities[0].name == "Alice"
    assert result.content_type == "meeting"
