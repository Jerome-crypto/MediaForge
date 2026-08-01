"""Unit tests for story quality analyzer."""
from __future__ import annotations

import json
from unittest.mock import MagicMock

from app.ai.storytelling.quality_analyzer import StoryQualityAnalyzer


def test_story_quality_analyzer():
    llm = MagicMock()
    llm.generate_sync.return_value = json.dumps(
        {
            "clarity": 8,
            "emotional_strength": 9,
            "narrative_flow": 7,
            "persuasiveness": 8,
            "completeness": 9,
            "overall_score": 8.2,
            "analysis_notes": "Very good",
        }
    )
    score = StoryQualityAnalyzer(llm=llm).analyze("Story text", "impact_story", "donors")
    assert score.overall_score == 8.2
    assert score.clarity == 8
