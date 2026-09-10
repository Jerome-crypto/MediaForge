"""Chatterbox TTS — MIT-licensed zero-shot voice cloning provider.

Chatterbox (by Resemble AI) exposes an OpenAI-compatible /v1/audio/speech
endpoint and supports zero-shot voice cloning via a multipart reference audio.

Self-hosting:
    docker compose --profile cloning up -d
    Set CHATTERBOX_BASE_URL=http://chatterbox:8004 in .env

Docs: https://github.com/devnen/Chatterbox-TTS-Server
"""
from __future__ import annotations

import io

import httpx

from app.ai.voice.providers.base import VoiceProvider
from app.ai.voice.schemas import AudioFile
from app.core.errors import ValidationError
from app.core.logging import get_logger

log = get_logger("mediaforge.voice.chatterbox")


class ChatterboxProvider(VoiceProvider):
    """Zero-shot voice cloning via self-hosted Chatterbox TTS server (MIT)."""

    engine_name = "chatterbox"

    def _base_url(self) -> str:
        from app.core.config import get_settings
        url = get_settings().chatterbox_base_url.rstrip("/")
        if not url:
            raise ValidationError(
                "Chatterbox is not configured. Set CHATTERBOX_BASE_URL in .env "
                "and start the service with: docker compose --profile cloning up"
            )
        return url

    def _headers(self) -> dict[str, str]:
        from app.core.config import get_settings
        key = get_settings().chatterbox_api_key
        return {"Authorization": f"Bearer {key}"} if key else {}

    async def synthesize(self, text: str, voice_id: str) -> AudioFile:
        """Standard synthesis using a named Chatterbox voice (no sample needed)."""
        url = f"{self._base_url()}/v1/audio/speech"
        payload = {
            "input": text,
            "voice": voice_id or "default",
            "model": "chatterbox",
            "response_format": "wav",
        }
        async with httpx.AsyncClient(timeout=120) as client:
            resp = await client.post(url, json=payload, headers=self._headers())
            if resp.status_code != 200:
                raise ValidationError(
                    f"Chatterbox synthesis failed ({resp.status_code}): {resp.text}"
                )
            data = resp.content

        return self._make_audio_file(data, text)

    async def synthesize_with_sample(
        self,
        text: str,
        sample_bytes: bytes,
        sample_filename: str = "sample.wav",
    ) -> AudioFile:
        """Zero-shot voice cloning: synthesize text in the style of the reference audio.

        Chatterbox accepts a multipart form where 'voice_sample' is the reference clip.
        A 3-15 second clean recording yields the best cloning results.
        """
        url = f"{self._base_url()}/v1/audio/speech"
        async with httpx.AsyncClient(timeout=180) as client:
            resp = await client.post(
                url,
                headers=self._headers(),
                data={
                    "input": text,
                    "model": "chatterbox",
                    "response_format": "wav",
                },
                files={
                    "voice_sample": (
                        sample_filename,
                        io.BytesIO(sample_bytes),
                        "audio/wav",
                    )
                },
            )
            if resp.status_code != 200:
                log.warning(
                    "chatterbox.cloning_synthesis_failed",
                    status=resp.status_code,
                    body=resp.text[:200],
                )
                raise ValidationError(
                    f"Chatterbox cloning synthesis failed ({resp.status_code}): {resp.text}"
                )
            data = resp.content

        return self._make_audio_file(data, text)

    @staticmethod
    def _make_audio_file(data: bytes, text: str) -> AudioFile:
        from app.ai.voice.providers.kokoro import (
            _estimate_duration_from_text,
            _estimate_duration_from_wav,
        )
        duration = _estimate_duration_from_wav(data) or _estimate_duration_from_text(text)
        return AudioFile(
            data=data,
            format="wav",
            duration_seconds=duration,
            content_type="audio/wav",
        )

    @classmethod
    def is_available(cls) -> bool:
        """Returns True if CHATTERBOX_BASE_URL is configured."""
        from app.core.config import get_settings
        return bool(get_settings().chatterbox_base_url)
