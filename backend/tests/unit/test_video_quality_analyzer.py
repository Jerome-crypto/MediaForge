"""Unit tests for video quality analyzer."""
from __future__ import annotations

import uuid

from app.ai.video_studio.quality_analyzer import VideoQualityAnalyzer
from app.ai.video_studio.schemas import MatchedAssetPlan, ScenePlan, VideoGenerationResult


def test_video_quality_analyzer():
    result = VideoGenerationResult(
        video_plan={"narration_synced": True},
        scenes=[
            ScenePlan(
                rank=1,
                title="Intro",
                description="Intro",
                narrative_section="intro",
                scene_type="intro",
                duration_seconds=5,
                start_offset_seconds=0,
                text_overlay={"headline": "Title"},
            ),
            ScenePlan(
                rank=2,
                title="Impact",
                description="Impact",
                narrative_section="impact",
                scene_type="image_slideshow",
                duration_seconds=8,
                start_offset_seconds=5,
                primary_asset_id=uuid.uuid4(),
                matched_assets=[MatchedAssetPlan(asset_id=uuid.uuid4(), match_score=0.8, match_reason="match")],
            ),
        ],
        subtitles=[],
        renders=[],
    )
    score = VideoQualityAnalyzer().analyze(result)
    assert score.overall_score > 0
