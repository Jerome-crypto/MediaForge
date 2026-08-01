"""Narration source text extraction."""
from __future__ import annotations

from app.core.errors import ValidationError
from app.models.generated_content import GeneratedContent
from app.models.podcast import Podcast
from app.models.story import Story


def extract_story_text(story: Story, *, prefer: str = "long") -> str:
    versions = story.__dict__.get("versions") or []
    if not versions:
        raise ValidationError("story has no versions to narrate")
    order = {"long": 0, "medium": 1, "short": 2, "executive_summary": 3}
    ranked = sorted(versions, key=lambda v: order.get(v.version, 99))
    if prefer in order:
        for item in ranked:
            if item.version == prefer:
                return item.content.strip()
    return ranked[0].content.strip()


def extract_podcast_script_text(podcast: Podcast) -> str:
    scripts = podcast.__dict__.get("scripts") or []
    if not scripts:
        raise ValidationError("podcast has no scripts to narrate")
    for script_type in ("full_script", "multi_host", "host_guide"):
        for script in scripts:
            if script.script_type == script_type:
                return script.content.strip()
    return scripts[0].content.strip()


def extract_generated_content_text(content: GeneratedContent, *, prefer: str = "long") -> str:
    versions = content.__dict__.get("versions") or []
    if not versions:
        raise ValidationError("generated content has no versions to narrate")
    order = {"long": 0, "medium": 1, "short": 2}
    ranked = sorted(versions, key=lambda v: order.get(v.version, 99))
    if prefer in order:
        for item in ranked:
            if item.version == prefer:
                return item.content.strip()
    return ranked[0].content.strip()


STYLE_PREFIXES = {
    "normal": "",
    "formal": "Deliver in a formal, polished tone. ",
    "inspirational": "Deliver with warmth and inspiration. ",
    "conversational": "Deliver in a friendly conversational tone. ",
    "documentary": "Deliver in a calm documentary narration style. ",
    "educational": "Deliver clearly as an educational narrator. ",
}


def apply_narration_style(text: str, style: str) -> str:
    prefix = STYLE_PREFIXES.get(style, "")
    if not prefix:
        return text
    return prefix + text


PREVIEW_SAMPLE_TEXT = (
    "Hello, I'm your MediaForge narrator. This short preview helps you choose "
    "the right voice for your story, podcast, or article."
)
