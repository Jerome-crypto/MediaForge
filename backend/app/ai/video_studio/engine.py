"""Story video generation engine."""
from __future__ import annotations

import uuid

from app.ai.video_studio.asset_matcher import AssetMatcher
from app.ai.video_studio.quality_analyzer import VideoQualityAnalyzer
from app.ai.video_studio.rendering.service import VideoRenderService
from app.ai.video_studio.scene_builder import SceneBuilder
from app.ai.video_studio.schemas import ScenePlan, SubtitlePlan, VideoGenerationResult
from app.ai.video_studio.subtitle_engine import SubtitleEngine
from app.core.errors import ValidationError
from app.models.asset import Asset
from app.models.story import Story
from app.models.video import VideoAspectRatio, VideoResolution, VideoTemplateType
from app.models.voice import Narration


class StoryVideoEngine:
    def __init__(
        self,
        scene_builder: SceneBuilder | None = None,
        asset_matcher: AssetMatcher | None = None,
        subtitle_engine: SubtitleEngine | None = None,
        render_service: VideoRenderService | None = None,
        quality_analyzer: VideoQualityAnalyzer | None = None,
    ) -> None:
        self._scene_builder = scene_builder or SceneBuilder()
        self._asset_matcher = asset_matcher or AssetMatcher()
        self._subtitle_engine = subtitle_engine or SubtitleEngine()
        self._render_service = render_service or VideoRenderService()
        self._quality_analyzer = quality_analyzer or VideoQualityAnalyzer()

    def generate_video(
        self,
        *,
        project_id: uuid.UUID,
        video_project_id: uuid.UUID,
        story: Story,
        assets: list[Asset],
        template_type: str,
        aspect_ratios: list[str],
        resolution: str,
        narration: Narration | None = None,
        brand: dict | None = None,
    ) -> VideoGenerationResult:
        self._validate_template(template_type)
        self._validate_aspect_ratios(aspect_ratios)
        self._validate_resolution(resolution)

        scenes = self._scene_builder.build(story)
        scenes = self._asset_matcher.match(scenes, assets)
        narration_synced = False
        if narration:
            scenes, narration_synced = self._sync_with_narration(scenes, narration)

        subtitle_plans = self._subtitle_engine.generate(scenes)
        stored_subtitles: list[SubtitlePlan] = []
        for subtitle in subtitle_plans:
            key = self._render_service.store_subtitle(
                project_id=project_id,
                video_project_id=video_project_id,
                fmt=subtitle.format,
                content=subtitle.content,
            )
            stored_subtitles.append(
                SubtitlePlan(
                    format=subtitle.format,
                    language=subtitle.language,
                    content=subtitle.content,
                    storage_path=key,
                )
            )

        renders = self._render_service.render_project(
            project_id=project_id,
            video_project_id=video_project_id,
            scenes=scenes,
            aspect_ratios=aspect_ratios,
            resolution=resolution,
            assets=assets,
            brand=brand,
            narration=narration,
        )

        video_plan = {
            "template_type": template_type,
            "aspect_ratios": aspect_ratios,
            "resolution": resolution,
            "scene_count": len(scenes),
            "narration_synced": narration_synced,
            "brand": brand or {},
        }
        result = VideoGenerationResult(
            video_plan=video_plan,
            scenes=scenes,
            subtitles=stored_subtitles,
            renders=renders,
        )
        result.score = self._quality_analyzer.analyze(result)
        return result

    @staticmethod
    def _sync_with_narration(scenes: list[ScenePlan], narration: Narration) -> tuple[list[ScenePlan], bool]:
        audio_assets = narration.__dict__.get("audio_assets") or []
        if not audio_assets:
            return scenes, False
        duration = max((asset.duration_seconds or 0.0) for asset in audio_assets)
        if duration <= 0:
            return scenes, False
        per_scene = duration / max(len(scenes), 1)
        offset = 0.0
        synced: list[ScenePlan] = []
        for scene in scenes:
            synced.append(
                ScenePlan(
                    rank=scene.rank,
                    title=scene.title,
                    description=scene.description,
                    narrative_section=scene.narrative_section,
                    scene_type=scene.scene_type,
                    duration_seconds=round(per_scene, 2),
                    start_offset_seconds=round(offset, 2),
                    text_overlay=scene.text_overlay,
                    primary_asset_id=scene.primary_asset_id,
                    matched_assets=scene.matched_assets,
                )
            )
            offset += per_scene
        return synced, True

    @staticmethod
    def _validate_template(template_type: str) -> None:
        allowed = {item.value for item in VideoTemplateType}
        if template_type not in allowed:
            raise ValidationError(f"invalid template_type. allowed: {sorted(allowed)}")

    @staticmethod
    def _validate_aspect_ratios(aspect_ratios: list[str]) -> None:
        allowed = {item.value for item in VideoAspectRatio}
        if not aspect_ratios:
            raise ValidationError("aspect_ratios cannot be empty")
        for ratio in aspect_ratios:
            if ratio not in allowed:
                raise ValidationError(f"invalid aspect ratio: {ratio}")

    @staticmethod
    def _validate_resolution(resolution: str) -> None:
        allowed = {item.value for item in VideoResolution}
        if resolution not in allowed:
            raise ValidationError(f"invalid resolution. allowed: {sorted(allowed)}")
