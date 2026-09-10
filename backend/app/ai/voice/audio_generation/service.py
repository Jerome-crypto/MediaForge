"""Audio generation, format conversion, and MinIO storage."""
from __future__ import annotations

import subprocess
import tempfile
import uuid
from pathlib import Path

from app.ai.voice.schemas import AudioFile, StoredAudioAsset
from app.storage.minio import (
    AUDIO_PREVIEWS_BUCKET,
    NARRATIONS_BUCKET,
    VOICES_BUCKET,
    put_object,
    signed_url,
)


class AudioGenerationService:
    """Persist synthesized audio and optional MP3 conversion."""

    def store_narration_asset(
        self,
        *,
        project_id: uuid.UUID,
        narration_id: uuid.UUID,
        audio: AudioFile,
        audio_format: str,
    ) -> StoredAudioAsset:
        if audio_format == "mp3":
            payload = self._to_mp3(audio)
            content_type = "audio/mpeg"
            ext = "mp3"
        else:
            payload = audio
            content_type = audio.content_type
            ext = audio.format

        key = f"{project_id}/{narration_id}/narration.{ext}"
        put_object(NARRATIONS_BUCKET, key, payload.data, content_type=content_type)
        return StoredAudioAsset(
            format=audio_format,
            storage_path=key,
            duration_seconds=payload.duration_seconds,
            file_size=len(payload.data),
            content_type=content_type,
            download_url=signed_url(NARRATIONS_BUCKET, key),
        )

    def store_voice_preview(
        self,
        *,
        voice_id: uuid.UUID,
        audio: AudioFile,
    ) -> StoredAudioAsset:
        key = f"{voice_id}/preview.wav"
        put_object(AUDIO_PREVIEWS_BUCKET, key, audio.data, content_type=audio.content_type)
        return StoredAudioAsset(
            format="preview",
            storage_path=key,
            duration_seconds=audio.duration_seconds,
            file_size=len(audio.data),
            content_type=audio.content_type,
            download_url=signed_url(AUDIO_PREVIEWS_BUCKET, key),
        )

    def store_voice_sample(
        self,
        *,
        voice_id: uuid.UUID,
        audio: AudioFile,
    ) -> str:
        key = f"{voice_id}/sample.wav"
        put_object(VOICES_BUCKET, key, audio.data, content_type=audio.content_type)
        return key

    @staticmethod
    def _to_mp3(audio: AudioFile) -> AudioFile:
        # If already MP3, return as-is — no re-encoding, no quality loss
        if audio.format == "mp3" or audio.content_type == "audio/mpeg":
            return audio

        with tempfile.TemporaryDirectory() as tmp:
            ext = audio.format or "wav"
            in_path = Path(tmp) / f"input.{ext}"
            mp3_path = Path(tmp) / "output.mp3"
            in_path.write_bytes(audio.data)
            cmd = [
                "ffmpeg",
                "-y",
                "-i",
                str(in_path),
                "-codec:a",
                "libmp3lame",
                "-qscale:a",
                "2",
                str(mp3_path),
            ]
            try:
                subprocess.run(cmd, check=True, capture_output=True, text=True)
            except FileNotFoundError as exc:
                raise RuntimeError("ffmpeg is required for MP3 narration export") from exc
            except subprocess.CalledProcessError as exc:
                raise RuntimeError(f"MP3 conversion failed: {exc.stderr}") from exc
            data = mp3_path.read_bytes()
        return AudioFile(
            data=data,
            format="mp3",
            duration_seconds=audio.duration_seconds,
            content_type="audio/mpeg",
        )
