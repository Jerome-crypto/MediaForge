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


# Engines that synthesize text literally — never inject natural-language prefixes
_TTS_ENGINES = {"edge_tts", "kokoro", "piper", "cloning", "elevenlabs", "chatterbox"}

STYLE_PREFIXES = {
    "normal": "",
    "formal": "Deliver in a formal, polished tone. ",
    "inspirational": "Deliver with warmth and inspiration. ",
    "conversational": "Deliver in a friendly conversational tone. ",
    "documentary": "Deliver in a calm documentary narration style. ",
    "educational": "Deliver clearly as an educational narrator. ",
}


def apply_narration_style(text: str, style: str, *, engine: str = "edge_tts") -> str:
    """Apply a narration style to text.

    TTS synthesis engines read every character literally, so injecting
    a natural-language prompt prefix would be spoken aloud verbatim.
    Style prefixes are only meaningful for future LLM-pipeline usages.
    """
    if engine in _TTS_ENGINES:
        return text  # TTS reads everything — no prefix injection
    prefix = STYLE_PREFIXES.get(style, "")
    return prefix + text if prefix else text


PREVIEW_SAMPLE_TEXT = (
    "Hello, I'm your MediaForge narrator. This short preview helps you choose "
    "the right voice for your story, podcast, or article."
)
