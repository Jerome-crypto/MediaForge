"""Unit tests for timeline builder."""
from __future__ import annotations

from app.ai.media_intelligence.schemas import ActivityPlan, MediaAnalysisResult, ScenePlan, SpeakerPlan
from app.ai.media_intelligence.timeline import TimelineBuilder


def test_timeline_builder_aligns_entries():
    result = MediaAnalysisResult(
        duration_seconds=120.0,
        scenes=[
            ScenePlan(
                rank=1,
                start_seconds=0.0,
                end_seconds=60.0,
                duration_seconds=60.0,
                description="Scene 1",
                visual_description="Workshop scene",
            )
        ],
        speakers=[
            SpeakerPlan(speaker_label="Speaker A", start_seconds=0.0, end_seconds=120.0, segment_count=1)
        ],
        activities=[
            ActivityPlan(
                activity_type="training",
                start_seconds=0.0,
                end_seconds=120.0,
                confidence=0.8,
                description="Training",
            )
        ],
    )
    entries = TimelineBuilder().build(result, transcript_excerpt="Community training transcript.")
    assert any(entry.entry_type == "transcript" for entry in entries)
    assert any(entry.entry_type == "scene" for entry in entries)
    assert any(entry.entry_type == "speaker" for entry in entries)
