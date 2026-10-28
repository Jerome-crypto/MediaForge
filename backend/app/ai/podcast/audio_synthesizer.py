"""Multi-voice podcast audio synthesizer using Edge-TTS + FFmpeg.

Renders dialogue turns into a single stitched MP3 podcast episode with:
- Distinct neural voices per speaker (via Edge-TTS)
- Conversational pauses between turns (~300ms)
- Optional background music at low volume with intro/outro fades
"""
from __future__ import annotations

import asyncio
import subprocess
import tempfile
import uuid
from dataclasses import dataclass, field
from pathlib import Path

from app.ai.podcast.dialogue_parser import DialogueTurn, parse_dialogue
from app.ai.voice.schemas import AudioFile
from app.core.config import ensure_ffmpeg_in_path, get_settings
from app.core.logging import get_logger
from app.storage.minio import NARRATIONS_BUCKET, put_object, signed_url

log = get_logger("mediaforge.podcast.audio_synthesizer")


@dataclass(slots=True)
class PodcastAudioResult:
    """Output of a podcast audio synthesis."""
    storage_path: str
    download_url: str
    duration_seconds: float
    file_size: int
    format: str = "mp3"
    content_type: str = "audio/mpeg"
    segments_rendered: int = 0


class PodcastAudioSynthesizer:
    """Synthesize a full podcast episode from a script using Edge-TTS and FFmpeg."""

    # Silence duration (seconds) between dialogue turns for natural pacing
    TURN_PAUSE_SECONDS: float = 0.35
    # Background music attenuation in dB (negative = quieter)
    MUSIC_VOLUME_DB: float = -22.0
    # Fade duration for intro/outro music
    MUSIC_FADE_SECONDS: float = 3.0

    def __init__(self) -> None:
        ensure_ffmpeg_in_path()

    async def synthesize_episode(
        self,
        *,
        script_content: str,
        project_id: uuid.UUID,
        podcast_id: uuid.UUID,
        voice_overrides: dict[str, str] | None = None,
        background_music_path: str | None = None,
    ) -> PodcastAudioResult:
        """End-to-end: parse script → TTS each turn → concat → store in MinIO."""
        turns = parse_dialogue(script_content, voice_overrides=voice_overrides)
        if not turns:
            raise ValueError("No dialogue turns found in podcast script.")

        log.info(
            "podcast.audio.start",
            podcast_id=str(podcast_id),
            num_turns=len(turns),
            speakers=list({t.speaker for t in turns}),
        )

        with tempfile.TemporaryDirectory(prefix="mf_podcast_") as tmp_dir:
            tmp = Path(tmp_dir)

            # 1. Synthesize each turn via Edge-TTS
            segment_paths = await self._synthesize_turns(turns, tmp)

            if not segment_paths:
                raise RuntimeError("No audio segments were synthesized successfully.")

            # 2. Generate silence file for pauses between turns
            silence_path = tmp / "silence.mp3"
            self._generate_silence(silence_path, self.TURN_PAUSE_SECONDS)

            # 3. Concatenate all segments with pauses
            concat_path = tmp / "podcast_raw.mp3"
            self._concat_segments(segment_paths, silence_path, concat_path)

            # 4. Optionally mix background music
            final_path = concat_path
            if background_music_path and Path(background_music_path).exists():
                final_path = tmp / "podcast_final.mp3"
                self._mix_background_music(concat_path, Path(background_music_path), final_path)

            # 5. Get duration
            duration = self._probe_duration(final_path)

            # 6. Store in MinIO
            audio_data = final_path.read_bytes()
            storage_key = f"{project_id}/{podcast_id}/episode.mp3"
            put_object(NARRATIONS_BUCKET, storage_key, audio_data, content_type="audio/mpeg")
            url = signed_url(NARRATIONS_BUCKET, storage_key)

            result = PodcastAudioResult(
                storage_path=storage_key,
                download_url=url,
                duration_seconds=duration,
                file_size=len(audio_data),
                segments_rendered=len(segment_paths),
            )
            log.info(
                "podcast.audio.complete",
                podcast_id=str(podcast_id),
                duration=duration,
                segments=len(segment_paths),
                size_kb=len(audio_data) // 1024,
            )
            return result

    async def _synthesize_turns(
        self,
        turns: list[DialogueTurn],
        output_dir: Path,
    ) -> list[Path]:
        """Synthesize each dialogue turn using Edge-TTS, returning paths to mp3 files."""
        segment_paths: list[Path] = []

        for turn in turns:
            out_path = output_dir / f"turn_{turn.order:04d}.mp3"
            try:
                await self._synthesize_single(turn.text, turn.voice_id, out_path)
                if out_path.exists() and out_path.stat().st_size > 0:
                    segment_paths.append(out_path)
                else:
                    log.warning(
                        "podcast.audio.empty_segment",
                        speaker=turn.speaker,
                        order=turn.order,
                    )
            except Exception as exc:
                log.warning(
                    "podcast.audio.segment_failed",
                    speaker=turn.speaker,
                    order=turn.order,
                    error=str(exc),
                )
                # Try fallback voice
                try:
                    await self._synthesize_single(
                        turn.text, "en-US-AvaNeural", out_path
                    )
                    if out_path.exists() and out_path.stat().st_size > 0:
                        segment_paths.append(out_path)
                except Exception:
                    pass  # Skip this segment entirely

        return segment_paths

    @staticmethod
    async def _synthesize_single(text: str, voice_id: str, output_path: Path) -> None:
        """Synthesize a single text chunk using Edge-TTS."""
        try:
            import edge_tts
        except ImportError:
            raise RuntimeError(
                "edge-tts library is required for podcast audio. Install with: pip install edge-tts"
            )

        communicate = edge_tts.Communicate(text, voice_id)
        await communicate.save(str(output_path))

    @staticmethod
    def _generate_silence(output_path: Path, duration_seconds: float) -> None:
        """Generate a silent MP3 file of given duration using FFmpeg."""
        cmd = [
            "ffmpeg", "-y",
            "-f", "lavfi",
            "-i", f"anullsrc=r=44100:cl=mono",
            "-t", str(duration_seconds),
            "-codec:a", "libmp3lame",
            "-qscale:a", "9",
            str(output_path),
        ]
        subprocess.run(cmd, check=True, capture_output=True, timeout=10)

    @staticmethod
    def _concat_segments(
        segment_paths: list[Path],
        silence_path: Path,
        output_path: Path,
    ) -> None:
        """Concatenate audio segments with silence pauses using FFmpeg concat filter."""
        # Build a concat list file
        list_file = output_path.parent / "concat_list.txt"
        with list_file.open("w", encoding="utf-8") as f:
            for i, seg in enumerate(segment_paths):
                f.write(f"file '{seg.as_posix()}'\n")
                # Add silence between turns (not after last)
                if i < len(segment_paths) - 1:
                    f.write(f"file '{silence_path.as_posix()}'\n")

        cmd = [
            "ffmpeg", "-y",
            "-f", "concat",
            "-safe", "0",
            "-i", str(list_file),
            "-codec:a", "libmp3lame",
            "-qscale:a", "2",
            "-ac", "2",
            "-ar", "44100",
            str(output_path),
        ]
        subprocess.run(cmd, check=True, capture_output=True, timeout=600)

    def _mix_background_music(
        self,
        voice_path: Path,
        music_path: Path,
        output_path: Path,
    ) -> None:
        """Mix background music under voice track with volume ducking and fade in/out."""
        voice_duration = self._probe_duration(voice_path)
        fade_out_start = max(0.0, voice_duration - self.MUSIC_FADE_SECONDS)

        # Complex filter: loop music to match voice duration, attenuate, fade in/out, then mix
        filter_complex = (
            f"[1:a]aloop=loop=-1:size=2e+09,atrim=0:{voice_duration},"
            f"volume={self.MUSIC_VOLUME_DB}dB,"
            f"afade=t=in:st=0:d={self.MUSIC_FADE_SECONDS},"
            f"afade=t=out:st={fade_out_start}:d={self.MUSIC_FADE_SECONDS}[music];"
            f"[0:a][music]amix=inputs=2:duration=first:dropout_transition=2[out]"
        )
        cmd = [
            "ffmpeg", "-y",
            "-i", str(voice_path),
            "-i", str(music_path),
            "-filter_complex", filter_complex,
            "-map", "[out]",
            "-codec:a", "libmp3lame",
            "-qscale:a", "2",
            str(output_path),
        ]
        subprocess.run(cmd, check=True, capture_output=True, timeout=600)

    @staticmethod
    def _probe_duration(audio_path: Path) -> float:
        """Get the duration of an audio file using FFprobe."""
        cmd = [
            "ffprobe",
            "-v", "quiet",
            "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1",
            str(audio_path),
        ]
        try:
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
            return float(result.stdout.strip())
        except (ValueError, subprocess.TimeoutExpired, FileNotFoundError):
            return 0.0
