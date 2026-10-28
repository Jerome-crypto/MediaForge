"""Parse podcast scripts into structured dialogue turns for multi-voice TTS synthesis."""
from __future__ import annotations

import re
from dataclasses import dataclass, field


@dataclass(slots=True)
class DialogueTurn:
    """A single spoken segment in a podcast."""
    speaker: str
    text: str
    voice_id: str = ""
    order: int = 0


# Common patterns used by PodcastEngine to label speakers in markdown scripts
_SPEAKER_PATTERNS = [
    # [Host 1]: text  or  [Host 2]: text
    re.compile(r"^\[(?P<speaker>[^\]]+)\]\s*:\s*(?P<text>.+)", re.MULTILINE),
    # **Host 1:** text
    re.compile(r"^\*\*(?P<speaker>[^*]+)\*\*\s*:\s*(?P<text>.+)", re.MULTILINE),
    # Host 1: text  (with capitalized name followed by colon)
    re.compile(r"^(?P<speaker>Host\s*\d+|Speaker\s*[A-Z]|Interviewer|Guest(?:\s*\d+)?|Narrator)\s*:\s*(?P<text>.+)", re.MULTILINE | re.IGNORECASE),
]

# Default voice assignments for multi-host podcasts (Edge-TTS neural voices)
DEFAULT_HOST_VOICES: dict[str, str] = {
    "host 1": "en-US-AndrewNeural",
    "host 2": "en-US-JennyNeural",
    "host 3": "en-US-GuyNeural",
    "host 4": "en-US-AvaNeural",
    "host1": "en-US-AndrewNeural",
    "host2": "en-US-JennyNeural",
    "interviewer": "en-US-AndrewNeural",
    "guest": "en-US-JennyNeural",
    "guest 1": "en-US-JennyNeural",
    "guest 2": "en-US-GuyNeural",
    "narrator": "en-US-AvaNeural",
    "speaker a": "en-US-AndrewNeural",
    "speaker b": "en-US-JennyNeural",
    "speaker c": "en-US-GuyNeural",
}

# Cycle through these voices for any unrecognized speakers
_VOICE_CYCLE = [
    "en-US-AndrewNeural",
    "en-US-JennyNeural",
    "en-US-GuyNeural",
    "en-US-AvaNeural",
    "en-US-BrianNeural",
    "en-US-EmmaNeural",
]


def parse_dialogue(script_content: str, voice_overrides: dict[str, str] | None = None) -> list[DialogueTurn]:
    """Parse a podcast script into ordered DialogueTurns.

    Supports formats:
    - [Host 1]: Hello everyone...
    - **Host 1:** Hello everyone...
    - Host 1: Hello everyone...

    Falls back to splitting by paragraphs if no speaker markers detected.
    """
    overrides = voice_overrides or {}
    turns: list[DialogueTurn] = []

    # Try each pattern until one produces matches
    for pattern in _SPEAKER_PATTERNS:
        matches = list(pattern.finditer(script_content))
        if matches:
            turns = _turns_from_matches(script_content, matches, pattern, overrides)
            break

    # Fallback: no speaker markers — split by double newline, alternate speakers
    if not turns:
        turns = _turns_from_paragraphs(script_content, overrides)

    # Assign order numbers
    for idx, turn in enumerate(turns):
        turn.order = idx

    return turns


def _turns_from_matches(
    script_content: str,
    matches: list[re.Match],
    pattern: re.Pattern,
    overrides: dict[str, str],
) -> list[DialogueTurn]:
    """Build DialogueTurns from regex matches, capturing multi-line text between markers."""
    turns: list[DialogueTurn] = []
    seen_speakers: dict[str, int] = {}

    for i, match in enumerate(matches):
        speaker = match.group("speaker").strip()

        # Grab all text from current match to next match (or end of string)
        start = match.start("text")
        end = matches[i + 1].start() if i + 1 < len(matches) else len(script_content)
        raw_text = script_content[start:end].strip()

        # Clean up markdown artifacts
        text = _clean_text(raw_text)
        if not text:
            continue

        # Track unique speakers for voice assignment
        if speaker.lower() not in seen_speakers:
            seen_speakers[speaker.lower()] = len(seen_speakers)

        voice_id = _resolve_voice(speaker, seen_speakers[speaker.lower()], overrides)
        turns.append(DialogueTurn(speaker=speaker, text=text, voice_id=voice_id))

    return turns


def _turns_from_paragraphs(
    script_content: str,
    overrides: dict[str, str],
) -> list[DialogueTurn]:
    """Fallback: split by paragraphs, alternate between Host 1 and Host 2."""
    paragraphs = [p.strip() for p in script_content.split("\n\n") if p.strip()]
    if not paragraphs:
        return []

    turns: list[DialogueTurn] = []
    speakers = ["Host 1", "Host 2"]
    for idx, para in enumerate(paragraphs):
        text = _clean_text(para)
        if not text or len(text) < 5:
            continue
        speaker = speakers[idx % 2]
        voice_id = _resolve_voice(speaker, idx % 2, overrides)
        turns.append(DialogueTurn(speaker=speaker, text=text, voice_id=voice_id))

    return turns


def _resolve_voice(speaker: str, speaker_index: int, overrides: dict[str, str]) -> str:
    """Resolve the Edge-TTS voice ID for a speaker."""
    key = speaker.lower().strip()

    # 1. User-specified override
    if key in overrides:
        return overrides[key]

    # 2. Default mapping
    if key in DEFAULT_HOST_VOICES:
        return DEFAULT_HOST_VOICES[key]

    # 3. Cycle through available voices
    return _VOICE_CYCLE[speaker_index % len(_VOICE_CYCLE)]


def _clean_text(text: str) -> str:
    """Remove markdown formatting, stage directions, and normalize whitespace."""
    # Remove stage directions like (pauses), [laughs], etc.
    text = re.sub(r"\([^)]*\)", "", text)
    text = re.sub(r"\[[^\]]*\]", "", text)
    # Remove markdown bold/italic markers
    text = re.sub(r"\*{1,3}", "", text)
    # Remove leading hashes (headers)
    text = re.sub(r"^#+\s*", "", text, flags=re.MULTILINE)
    # Remove horizontal rules
    text = re.sub(r"^-{3,}$", "", text, flags=re.MULTILINE)
    # Collapse whitespace
    text = re.sub(r"\s+", " ", text).strip()
    return text
