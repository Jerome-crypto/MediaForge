"""Break stories into video scenes."""
from __future__ import annotations

from app.ai.video_studio.schemas import ScenePlan
from app.models.story import Story
from app.models.video import SceneType


NARRATIVE_SECTIONS = [
    ("challenge", "Challenge", SceneType.STORY_SECTION.value),
    ("intervention", "Intervention", SceneType.STORY_SECTION.value),
    ("impact", "Impact", SceneType.STORY_SECTION.value),
    ("future", "Future Direction", SceneType.STORY_SECTION.value),
]

ARC_FIELD_MAP = {
    "challenge": "arc_challenge",
    "intervention": "arc_action",
    "impact": "arc_result",
    "future": "arc_future_direction",
}


class SceneBuilder:
    def build(self, story: Story, *, default_scene_duration: float = 8.0) -> list[ScenePlan]:
        scenes: list[ScenePlan] = []
        rank = 1
        offset = 0.0

        scenes.append(
            ScenePlan(
                rank=rank,
                title="Introduction",
                description=story.arc_beginning or "Opening scene",
                narrative_section="intro",
                scene_type=SceneType.INTRO.value,
                duration_seconds=default_scene_duration * 0.75,
                start_offset_seconds=offset,
                text_overlay={"headline": _story_title(story)},
            )
        )
        offset += scenes[-1].duration_seconds
        rank += 1

        for section_key, section_title, scene_type in NARRATIVE_SECTIONS:
            field_name = ARC_FIELD_MAP[section_key]
            description = getattr(story, field_name, None) or story.arc_conflict
            if not description:
                continue
            scenes.append(
                ScenePlan(
                    rank=rank,
                    title=section_title,
                    description=description,
                    narrative_section=section_key,
                    scene_type=scene_type,
                    duration_seconds=default_scene_duration,
                    start_offset_seconds=offset,
                    text_overlay={"headline": section_title, "body": description[:160]},
                )
            )
            offset += default_scene_duration
            rank += 1

        scenes.append(
            ScenePlan(
                rank=rank,
                title="Conclusion",
                description="Closing message",
                narrative_section="outro",
                scene_type=SceneType.OUTRO.value,
                duration_seconds=default_scene_duration * 0.75,
                start_offset_seconds=offset,
                text_overlay={"headline": "Thank You", "cta": "Learn more about our impact"},
            )
        )
        return scenes


def _story_title(story: Story) -> str:
    versions = story.__dict__.get("versions") or []
    for version in versions:
        if version.title:
            return version.title
    return "Impact Story"
