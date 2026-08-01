"""Unit tests for scene builder."""
from __future__ import annotations

import uuid

from app.ai.video_studio.scene_builder import SceneBuilder
from app.models.story import Story, StoryVersion


def test_scene_builder_creates_story_scenes():
    story = Story(
        project_id=uuid.uuid4(),
        knowledge_record_id=uuid.uuid4(),
        story_type="impact_story",
        audience="donors",
        framework_type="challenge_action_impact",
        status="completed",
        progress_percent=100,
        arc_beginning="Community faced water shortages.",
        arc_challenge="Limited access to clean water.",
        arc_action="Installed new wells.",
        arc_result="Health outcomes improved.",
        arc_future_direction="Expand to neighboring villages.",
    )
    story.__dict__["versions"] = [
        StoryVersion(story_id=story.id, version="long", title="Water for All", content="Story body")
    ]
    scenes = SceneBuilder().build(story)
    assert len(scenes) >= 5
    assert scenes[0].scene_type == "intro"
    assert any(scene.narrative_section == "impact" for scene in scenes)
