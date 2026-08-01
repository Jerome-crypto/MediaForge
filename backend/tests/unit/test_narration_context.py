"""Unit tests for narration context helpers."""
from __future__ import annotations

import uuid

from app.ai.voice.context import apply_narration_style, extract_story_text
from app.models.story import Story, StoryVersion


def test_apply_narration_style_prefix():
    result = apply_narration_style("Hello community.", "documentary")
    assert result.startswith("Deliver in a calm documentary")


def test_extract_story_text_prefers_long():
    story_id = uuid.uuid4()
    story = Story(
        project_id=uuid.uuid4(),
        knowledge_record_id=uuid.uuid4(),
        story_type="impact_story",
        audience="donors",
        framework_type="challenge_action_impact",
        status="completed",
        progress_percent=100,
    )
    story.id = story_id
    story.__dict__["versions"] = [
        StoryVersion(story_id=story_id, version="short", content="Short"),
        StoryVersion(story_id=story_id, version="long", content="Long story body"),
    ]
    assert extract_story_text(story, prefer="long") == "Long story body"
