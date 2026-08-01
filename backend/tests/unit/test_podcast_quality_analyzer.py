"""Unit tests for podcast quality analyzer."""
from __future__ import annotations

import json
from unittest.mock import MagicMock

from app.ai.podcast.quality_analyzer import PodcastQualityAnalyzer


def test_podcast_quality_analyzer():
    llm = MagicMock()
    llm.generate_sync.return_value = json.dumps(
        {
            "structure": 9,
            "clarity": 8,
            "engagement": 8,
            "flow": 7,
            "audience_fit": 9,
            "overall_score": 8.2,
            "analysis_notes": "Excellent",
        }
    )
    score = PodcastQualityAnalyzer(llm=llm).analyze("Episode plan", "interview_podcast", "donors")
    assert score.overall_score == 8.2
