"""Unit tests for podcast engine."""
from __future__ import annotations

import json
from unittest.mock import patch

import pytest

from app.ai.podcast.engine import PodcastEngine
from app.core.errors import ValidationError
from app.models.knowledge import KnowledgeRecord


def _knowledge() -> KnowledgeRecord:
    return KnowledgeRecord(
        short_summary="Interview summary",
        medium_summary="Discussion about community programs.",
        detailed_summary="Detailed interview notes",
        status="completed",
        progress_percent=100,
    )


@patch(
    "app.ai.providers.openai_compatible.OpenAICompatibleProvider.generate_sync",
    side_effect=[
        json.dumps(
            {
                "working_title": "Voices of Change",
                "title_options": {"interview": ["Voices of Change", "Community Impact"]},
                "descriptions": {"short": "Short desc", "long": "Long desc"},
                "key_takeaways": {"top_5": ["Takeaway 1"]},
                "outline": {"host_guide": "Guide"},
                "interview_questions": ["What changed?"],
                "chapters": [{"timestamp": "00:00", "title": "Intro", "rank": 1}],
                "show_notes": {"content": "Show notes", "metadata": {"summary": "Summary"}},
                "scripts": [{"script_type": "full_script", "content": "Full podcast script text"}],
            }
        ),
        json.dumps(
            {
                "structure": 8,
                "clarity": 8,
                "engagement": 7,
                "flow": 8,
                "audience_fit": 8,
                "overall_score": 7.8,
                "analysis_notes": "Strong episode plan",
            }
        ),
    ],
)
def test_podcast_engine_generates_episode(_mock_generate):
    result = PodcastEngine().generate_episode(
        knowledge_record=_knowledge(),
        podcast_format="interview_podcast",
        audience="donors",
        template_type="ngo_podcast",
    )
    assert result.working_title == "Voices of Change"
    assert len(result.chapters) == 1
    assert len(result.scripts) == 1
    assert result.score is not None


def test_podcast_engine_rejects_invalid_format():
    with pytest.raises(ValidationError):
        PodcastEngine().generate_episode(
            knowledge_record=_knowledge(),
            podcast_format="invalid",
            audience="donors",
            template_type="ngo_podcast",
        )
