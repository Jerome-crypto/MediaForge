"""Match project media assets to story scenes."""
from __future__ import annotations

import uuid

from app.ai.video_studio.schemas import MatchedAssetPlan, ScenePlan
from app.models.asset import Asset, AssetType
from app.models.video import SceneType


class AssetMatcher:
    def match(self, scenes: list[ScenePlan], assets: list[Asset]) -> list[ScenePlan]:
        media_assets = [
            asset
            for asset in assets
            if asset.file_type in {AssetType.IMAGE.value, AssetType.VIDEO.value}
        ]
        if not media_assets:
            return scenes

        image_assets = [a for a in media_assets if a.file_type == AssetType.IMAGE.value]
        video_assets = [a for a in media_assets if a.file_type == AssetType.VIDEO.value]
        image_idx = 0
        video_idx = 0

        updated: list[ScenePlan] = []
        for scene in scenes:
            matched: list[MatchedAssetPlan] = []
            primary_id: uuid.UUID | None = None

            if scene.scene_type in {SceneType.INTRO.value, SceneType.OUTRO.value, SceneType.TITLE_CARD.value}:
                updated.append(scene)
                continue

            keyword = (scene.narrative_section or scene.title).lower()
            best = self._best_keyword_match(media_assets, keyword)
            if best:
                matched.append(
                    MatchedAssetPlan(
                        asset_id=best.id,
                        match_score=0.9,
                        match_reason=f"keyword match for {keyword}",
                    )
                )
                primary_id = best.id
                scene_type = (
                    SceneType.VIDEO_CLIP.value
                    if best.file_type == AssetType.VIDEO.value
                    else SceneType.IMAGE_SLIDESHOW.value
                )
            elif image_assets:
                asset = image_assets[image_idx % len(image_assets)]
                image_idx += 1
                matched.append(
                    MatchedAssetPlan(
                        asset_id=asset.id,
                        match_score=0.6,
                        match_reason="round-robin image assignment",
                    )
                )
                primary_id = asset.id
                scene_type = SceneType.IMAGE_SLIDESHOW.value
            elif video_assets:
                asset = video_assets[video_idx % len(video_assets)]
                video_idx += 1
                matched.append(
                    MatchedAssetPlan(
                        asset_id=asset.id,
                        match_score=0.6,
                        match_reason="round-robin video assignment",
                    )
                )
                primary_id = asset.id
                scene_type = SceneType.VIDEO_CLIP.value
            else:
                scene_type = scene.scene_type

            updated.append(
                ScenePlan(
                    rank=scene.rank,
                    title=scene.title,
                    description=scene.description,
                    narrative_section=scene.narrative_section,
                    scene_type=scene_type,
                    duration_seconds=scene.duration_seconds,
                    start_offset_seconds=scene.start_offset_seconds,
                    text_overlay=scene.text_overlay,
                    primary_asset_id=primary_id,
                    matched_assets=matched,
                )
            )
        return updated

    @staticmethod
    def _best_keyword_match(assets: list[Asset], keyword: str) -> Asset | None:
        keyword_parts = [part for part in keyword.replace("_", " ").split() if len(part) > 3]
        best: Asset | None = None
        best_score = 0.0
        for asset in assets:
            haystack = f"{asset.file_name} {asset.original_filename}".lower()
            score = sum(1 for part in keyword_parts if part in haystack)
            if score > best_score:
                best = asset
                best_score = float(score)
        return best
