"""Background music mixer — amix with volume ducking under speech."""
from __future__ import annotations

from pathlib import Path

from app.core.logging import get_logger

log = get_logger("mediaforge.video_edit.music_mixer")

# Bundled royalty-free music tracks (CC0 / synthesized)
_MUSIC_DIR = Path(__file__).parent.parent.parent.parent / "assets" / "music"

MOOD_TRACKS: dict[str, str] = {
    "upbeat":       "upbeat_tech.mp3",
    "corporate":    "corporate_clean.mp3",
    "cinematic":    "cinematic_epic.mp3",
    "documentary":  "documentary_soft.mp3",
    "social_hype":  "social_hype.mp3",
    "calm":         "calm_ambient.mp3",
    "emotional":    "emotional_piano.mp3",
}

# Volume of the music bed relative to speech (0.0–1.0)
# 0.38 = ~-9dB under speech — clearly audible, warm, and engaging without distracting
DEFAULT_DUCK_VOLUME = 0.38


class MusicMixer:
    """
    Resolves a mood → bundled .mp3 track and builds FFmpeg filter_complex strings
    for mixing background music under speech with a simple volume duck.

    The filter loops the music track to match the video duration and then
    amix-es at an optimal volume so speech always sits on top clearly.
    """

    def get_music_path(self, mood: str) -> Path | None:
        """Return absolute path to the bundled track for ``mood``, or None."""
        if mood in ("none", "disabled", ""):
            return None
        filename = MOOD_TRACKS.get(mood)
        if not filename:
            log.warning("music_mixer.unknown_mood", mood=mood, available=list(MOOD_TRACKS))
            return None
        path = _MUSIC_DIR / filename
        if not path.exists():
            log.warning("music_mixer.track_missing", path=str(path))
            return None
        return path

    def build_filter_complex(
        self,
        music_path: Path,
        duck_volume: float = DEFAULT_DUCK_VOLUME,
        silence_af: str = "",
        has_speech: bool = True,
    ) -> tuple[str, str]:
        """
        Build an FFmpeg ``-filter_complex`` expression that:
        1. Loops the music track to match video duration (aloop)
        2. Attenuates it to ``duck_volume`` (volume filter)
        3. Mixes it with the original speech audio (amix) if speech is present
        4. Optionally chains in silence-removal audio filters

        Returns:
            (filter_complex_str, audio_output_label)

        Usage in FFmpeg command::

            ffmpeg -i video.mp4 -i music.mp3
                -filter_complex "<returned_str>"
                -map 0:v -map "[aout]"
                ...
        """
        if not has_speech:
            # No speech audio in source video — background music is the only audio
            filter_complex = f"[1:a]aloop=loop=-1:size=2147483647,volume={max(0.6, duck_volume * 2):.3f}[aout]"
            log.info("music_mixer.filter_built_music_only", mood_path=music_path.stem)
            return filter_complex, "[aout]"

        parts: list[str] = []

        # Speech audio pre-processing (silence removal, loudnorm)
        speech_out = "[0:a]"
        if silence_af:
            parts.append(f"[0:a]{silence_af}[speech_cut]")
            speech_out = "[speech_cut]"

        # Loop music + duck volume
        effective_duck = max(0.15, min(0.80, duck_volume))
        parts.append(
            f"[1:a]aloop=loop=-1:size=2147483647,volume={effective_duck:.3f}[bg]"
        )

        # Loudnorm on speech
        parts.append(
            f"{speech_out}loudnorm=I=-16:TP=-1.5:LRA=11[speech_norm]"
        )

        # Mix speech + background (normalize=0 ensures speech volume is not attenuated by amix)
        parts.append("[speech_norm][bg]amix=inputs=2:duration=first:dropout_transition=2:normalize=0[aout]")

        filter_complex = "; ".join(parts)
        log.info("music_mixer.filter_built", mood_path=music_path.stem, duck_volume=effective_duck)
        return filter_complex, "[aout]"

    @staticmethod
    def available_moods() -> list[str]:
        """Return list of mood IDs that have an on-disk track."""
        available = []
        for mood, filename in MOOD_TRACKS.items():
            if (_MUSIC_DIR / filename).exists():
                available.append(mood)
        return available
