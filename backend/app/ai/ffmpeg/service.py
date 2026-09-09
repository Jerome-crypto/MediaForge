"""FFmpeg audio extraction service."""
from __future__ import annotations

import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path

from app.core.errors import ValidationError

SUPPORTED_VIDEO_EXTENSIONS = {".mp4", ".mov", ".mkv", ".webm"}


@dataclass(slots=True)
class AudioExtractionResult:
    wav_path: Path
    duration_seconds: float | None


class FFmpegService:
    """Extract mono 16 kHz WAV audio from supported video containers."""

    def validate_video(self, filename: str) -> None:
        ext = Path(filename).suffix.lower()
        if ext not in SUPPORTED_VIDEO_EXTENSIONS:
            raise ValidationError(
                f"unsupported video format: {ext}. Supported: {', '.join(sorted(SUPPORTED_VIDEO_EXTENSIONS))}"
            )

    def _has_audio(self, video_path: Path) -> bool:
        cmd = [
            "ffprobe", "-v", "error",
            "-select_streams", "a:0",
            "-show_entries", "stream=codec_type",
            "-of", "default=noprint_wrappers=1:nokey=1",
            str(video_path),
        ]
        try:
            res = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
            return bool(res.stdout.strip())
        except Exception:
            return False

    def extract_audio(self, video_path: Path, output_path: Path | None = None) -> AudioExtractionResult:
        self.validate_video(video_path.name)
        if not video_path.exists():
            raise ValidationError(f"video file not found: {video_path}")

        if output_path is None:
            output_path = video_path.with_suffix(".wav")

        if not self._has_audio(video_path):
            duration = max(1.0, self._probe_duration(video_path))
            cmd = [
                "ffmpeg", "-y",
                "-f", "lavfi", "-i", "anullsrc=r=16000:cl=mono",
                "-t", str(duration),
                "-acodec", "pcm_s16le",
                "-ar", "16000",
                "-ac", "1",
                str(output_path),
            ]
        else:
            cmd = [
                "ffmpeg",
                "-y",
                "-i",
                str(video_path),
                "-vn",
                "-acodec",
                "pcm_s16le",
                "-ar",
                "16000",
                "-ac",
                "1",
                str(output_path),
            ]
        try:
            subprocess.run(cmd, check=True, capture_output=True, text=True)
        except FileNotFoundError as exc:
            raise ValidationError("ffmpeg is not installed or not on PATH") from exc
        except subprocess.CalledProcessError as exc:
            raise ValidationError(f"ffmpeg audio extraction failed: {exc.stderr}") from exc

        duration = self._probe_duration(output_path)
        return AudioExtractionResult(wav_path=output_path, duration_seconds=duration)

    def extract_audio_to_temp(self, video_bytes: bytes, filename: str) -> AudioExtractionResult:
        self.validate_video(filename)
        with tempfile.TemporaryDirectory() as tmp:
            video_path = Path(tmp) / Path(filename).name
            video_path.write_bytes(video_bytes)
            wav_path = Path(tmp) / f"{video_path.stem}.wav"
            result = self.extract_audio(video_path, wav_path)
            # Copy wav to a persistent temp file outside the context
            persistent = Path(tempfile.mkstemp(suffix=".wav")[1])
            persistent.write_bytes(wav_path.read_bytes())
            return AudioExtractionResult(
                wav_path=persistent,
                duration_seconds=result.duration_seconds,
            )

    @staticmethod
    def _probe_duration(audio_path: Path) -> float | None:
        cmd = [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "default=noprint_wrappers=1:nokey=1",
            str(audio_path),
        ]
        try:
            result = subprocess.run(cmd, check=True, capture_output=True, text=True)
            return float(result.stdout.strip())
        except (FileNotFoundError, subprocess.CalledProcessError, ValueError):
            return None
