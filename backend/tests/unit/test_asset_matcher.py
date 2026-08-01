"""Unit tests for asset matcher."""
from __future__ import annotations

import uuid

from app.ai.video_studio.asset_matcher import AssetMatcher
from app.ai.video_studio.scene_builder import SceneBuilder
from app.models.asset import Asset, AssetType
from app.models.story import Story


def test_asset_matcher_assigns_media():
    story = Story(
        project_id=uuid.uuid4(),
        knowledge_record_id=uuid.uuid4(),
        story_type="impact_story",
        audience="donors",
        framework_type="challenge_action_impact",
        status="completed",
        progress_percent=100,
        arc_beginning="Intro",
        arc_challenge="Challenge text",
        arc_action="Action text",
        arc_result="Impact text",
    )
    scenes = SceneBuilder().build(story)
    assets = [
        Asset(
            project_id=story.project_id,
            file_name="impact_photo.jpg",
            original_filename="impact_photo.jpg",
            file_type=AssetType.IMAGE.value,
            mime_type="image/jpeg",
            storage_path="p/impact.jpg",
            size=100,
        )
    ]
    assets[0].id = uuid.uuid4()
    matched = AssetMatcher().match(scenes, assets)
    assert any(scene.primary_asset_id for scene in matched)
