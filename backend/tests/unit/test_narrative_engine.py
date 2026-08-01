"""Unit tests for narrative engine."""
from __future__ import annotations

import json
from unittest.mock import patch

import pytest

from app.ai.storytelling.engine import NarrativeEngine
from app.core.errors import ValidationError
from app.models.knowledge import KnowledgeRecord


def _knowledge() -> KnowledgeRecord:
    return KnowledgeRecord(
        short_summary="Community meeting summary",
        medium_summary="The team discussed health program improvements.",
        detailed_summary="Detailed transcript summary",
        status="completed",
        progress_percent=100,
    )


@patch(
    "app.ai.providers.openai_compatible.OpenAICompatibleProvider.generate_sync",
    side_effect=[
        json.dumps({"framework_type": "challenge_action_impact"}),
        json.dumps(
            {
                "story_arc": {"beginning": "Start", "action": "Intervene", "result": "Improved outcomes"},
                "versions": [
                    {"version": "short", "content": "Short story"},
                    {"version": "medium", "content": "Medium story"},
                    {"version": "long", "content": "Long story content"},
                ],
                "quotes": [{"quote_type": "impact_quote", "quote_text": "Lives changed", "rank": 1}],
            }
        ),
        json.dumps(
            {
                "clarity": 8,
                "emotional_strength": 7,
                "narrative_flow": 8,
                "persuasiveness": 7,
                "completeness": 8,
                "overall_score": 7.6,
                "analysis_notes": "Strong story",
            }
        ),
    ],
)
def test_narrative_engine_generates_story(_mock_generate_sync):
    result = NarrativeEngine().generate_story(
        knowledge_record=_knowledge(),
        story_type="impact_story",
        audience="donors",
    )
    assert result.story_type == "impact_story"
    assert result.framework_type == "challenge_action_impact"
    assert len(result.versions) == 3
    assert result.score is not None
    assert result.score.overall_score > 0


def test_narrative_engine_rejects_invalid_story_type():
    with pytest.raises(ValidationError):
        NarrativeEngine().generate_story(
            knowledge_record=_knowledge(),
            story_type="unknown",
            audience="donors",
        )
