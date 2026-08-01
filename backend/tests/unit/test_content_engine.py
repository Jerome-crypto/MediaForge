"""Unit tests for content generation engine."""
from __future__ import annotations

import json
from unittest.mock import MagicMock

import pytest

from app.ai.content_studio.engine import ContentGenerationEngine
from app.core.errors import ValidationError
from app.models.knowledge import (
    AudienceProfile,
    ContentIntentRecord,
    KeyTakeaway,
    KnowledgeKeyword,
    KnowledgeRecord,
    KnowledgeTopic,
    Quote,
)


def _sample_knowledge() -> KnowledgeRecord:
    record = KnowledgeRecord(
        short_summary="Short summary.",
        medium_summary="Medium summary about community impact.",
        detailed_summary="Detailed summary " * 5,
        content_type="meeting",
        sentiment="positive",
        language="en",
    )
    record.audience_profile = AudienceProfile(audience_type="ngo")
    record.content_intent_record = ContentIntentRecord(primary_intent="report")
    record.keywords = [KnowledgeKeyword(keyword="impact", rank=1)]
    record.topics = [KnowledgeTopic(topic="Community Development", is_primary=True)]
    record.key_takeaways = [KeyTakeaway(takeaway="Collaboration matters", rank=1)]
    record.quotes = [Quote(quote_text="We made a difference.", speaker="Director", rank=1)]
    return record


def test_engine_generates_facebook_content():
    engine = ContentGenerationEngine()
    mock_llm = MagicMock()
    mock_llm.generate_sync.return_value = json.dumps(
        {
            "versions": [
                {
                    "version": "short",
                    "content": "Great impact update!",
                    "metadata": {"cta": "Learn more", "hashtags": ["#impact"]},
                },
                {
                    "version": "medium",
                    "content": "Our team achieved meaningful community outcomes this quarter.",
                    "metadata": {"cta": "Donate", "hashtags": ["#ngo"]},
                },
                {
                    "version": "long",
                    "content": "A longer post about our community development work and results.",
                    "metadata": {"cta": "Support us", "hashtags": ["#community"]},
                },
            ]
        }
    )
    from app.ai.content_studio.generators.registry import GENERATORS, FacebookGenerator

    original = GENERATORS["facebook_post"]
    GENERATORS["facebook_post"] = FacebookGenerator(llm=mock_llm)
    try:
        result = engine.generate(_sample_knowledge(), "facebook_post", "professional")
    finally:
        GENERATORS["facebook_post"] = original

    assert result.content_type == "facebook_post"
    assert result.tone == "professional"
    assert len(result.versions) == 3
    assert result.versions[0].version == "short"


def test_engine_rejects_invalid_content_type():
    engine = ContentGenerationEngine()
    with pytest.raises(ValidationError):
        engine.generate(_sample_knowledge(), "tiktok_post", "professional")


def test_engine_rejects_invalid_tone():
    engine = ContentGenerationEngine()
    with pytest.raises(ValidationError):
        engine.generate(_sample_knowledge(), "facebook_post", "sarcastic")
