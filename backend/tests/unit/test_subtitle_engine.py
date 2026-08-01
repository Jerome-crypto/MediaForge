"""Unit tests for subtitle engine."""
from __future__ import annotations

from app.ai.video_studio.scene_builder import SceneBuilder
from app.ai.video_studio.subtitle_engine import SubtitleEngine
from app.models.story import Story
import uuid


def test_subtitle_engine_generates_srt_and_vtt():
    story = Story(
        project_id=uuid.uuid4(),
        knowledge_record_id=uuid.uuid4(),
        story_type="impact_story",
        audience="donors",
        framework_type="challenge_action_impact",
        status="completed",
        progress_percent=100,
        arc_beginning="Intro",
        arc_challenge="Challenge",
        arc_action="Action",
        arc_result="Impact",
    )
    scenes = SceneBuilder().build(story)
    subtitles = SubtitleEngine().generate(scenes)
    assert len(subtitles) == 2
    assert subtitles[0].format == "srt"
    assert "WEBVTT" in subtitles[1].content
