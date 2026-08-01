"""Build podcast context from knowledge, transcript, and optional story."""
from __future__ import annotations

from app.ai.storytelling.context import build_story_context
from app.models.knowledge import KnowledgeRecord
from app.models.story import Story


def build_podcast_context(
    record: KnowledgeRecord,
    *,
    transcript: str | None = None,
    supplemental_text: str | None = None,
    story: Story | None = None,
) -> str:
    sections = [build_story_context(record, transcript=transcript, supplemental_text=supplemental_text)]

    if story and story.versions:
        story_text = "\n\n".join(
            f"[{v.version}] {v.title or ''}\n{v.content}" for v in sorted(story.versions, key=lambda x: x.version)
        )
        sections.append(f"GENERATED STORY ({story.story_type}):\n{story_text[:8000]}")

    return "\n\n".join(sections)
