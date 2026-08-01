"""Unit tests for media engine search wrapper."""
from __future__ import annotations

from app.ai.media_intelligence.engine import MediaIntelligenceEngine
from app.ai.media_intelligence.schemas import MediaAnalysisResult, ScenePlan


def test_engine_search_wrapper():
    result = MediaAnalysisResult(
        duration_seconds=60.0,
        scenes=[
            ScenePlan(
                rank=1,
                start_seconds=0.0,
                end_seconds=10.0,
                duration_seconds=10.0,
                visual_description="Presentation slides on entrepreneurship.",
            )
        ]
    )
    hits = MediaIntelligenceEngine().search(
        "entrepreneurship",
        result,
        transcript_text="Women entrepreneurship program.",
    )
    assert hits
