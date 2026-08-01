"""Unit tests for media search engine."""
from __future__ import annotations

from app.ai.media_intelligence.schemas import ActivityPlan, MediaAnalysisResult, OCRPlan, ScenePlan
from app.ai.media_intelligence.search import MediaSearchEngine


def test_media_search_finds_training_terms():
    result = MediaAnalysisResult(
        duration_seconds=120.0,
        scenes=[
            ScenePlan(
                rank=1,
                start_seconds=0.0,
                end_seconds=60.0,
                duration_seconds=60.0,
                visual_description="Community members participating in a skills training workshop.",
            )
        ],
        activities=[
            ActivityPlan(
                activity_type="training",
                start_seconds=0.0,
                end_seconds=120.0,
                confidence=0.8,
                description="Detected training context",
            )
        ],
        ocr_entries=[OCRPlan(detected_text="Women Entrepreneurship Program", timestamp_seconds=10.0)],
    )
    hits = MediaSearchEngine().search("training workshop", result)
    assert hits
    assert any("training" in hit.snippet.lower() or hit.source == "activity" for hit in hits)
