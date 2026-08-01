"""Story video quality analysis."""
from __future__ import annotations

from app.ai.video_studio.schemas import ScenePlan, VideoGenerationResult, VideoScoreResult


class VideoQualityAnalyzer:
    def analyze(self, result: VideoGenerationResult) -> VideoScoreResult:
        scenes = result.scenes
        matched_scenes = sum(1 for scene in scenes if scene.matched_assets or scene.primary_asset_id)
        scene_coverage = (matched_scenes / len(scenes) * 10) if scenes else 0.0

        narration_alignment = 8.5 if result.video_plan.get("narration_synced") else 6.0
        text_visibility = 8.0 if any(scene.text_overlay for scene in scenes) else 5.0
        asset_utilization = min(10.0, scene_coverage + 1.0)
        story_flow = 8.0 if len(scenes) >= 4 else 6.5

        overall = round(
            (scene_coverage + narration_alignment + text_visibility + asset_utilization + story_flow) / 5,
            2,
        )
        return VideoScoreResult(
            scene_coverage=round(scene_coverage, 2),
            narration_alignment=round(narration_alignment, 2),
            text_visibility=round(text_visibility, 2),
            asset_utilization=round(asset_utilization, 2),
            story_flow=round(story_flow, 2),
            overall_score=overall,
            analysis_notes="Automated story video quality assessment",
        )
