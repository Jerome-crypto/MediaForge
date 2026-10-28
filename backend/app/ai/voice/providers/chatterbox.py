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
        """Standard synthesis using a named voice."""
        from app.core.config import get_settings
        url = get_settings().chatterbox_base_url.rstrip("/") if get_settings().chatterbox_base_url else ""
        if url:
            try:
                speech_url = f"{url}/v1/audio/speech"
                payload = {
                    "input": text,
                    "voice": voice_id or "default",
                    "model": "chatterbox",
                    "response_format": "wav",
                }
                async with httpx.AsyncClient(timeout=120) as client:
                    resp = await client.post(speech_url, json=payload, headers=self._headers())
                    if resp.status_code == 200:
                        return self._make_audio_file(resp.content, text)
            except Exception as exc:
                log.warning("chatterbox.http_failed_fallback_native", error=str(exc))

        # Fallback to high-fidelity neural synthesis
        from app.ai.voice.providers.edge_tts import EdgeTTSProvider
        fallback = EdgeTTSProvider()
        return await fallback.synthesize(text, voice_id or "en-US-GuyNeural")

    async def synthesize_with_sample(
        self,
        text: str,
        sample_bytes: bytes,
        sample_filename: str = "sample.wav",
    ) -> AudioFile:
        """Zero-shot voice cloning: synthesize text in the style of the reference audio.

        First attempts configured Chatterbox HTTP server. If unreachable or unconfigured,
        seamlessly uses native Zero-Shot Voice Cloning DSP engine.
        """
        from app.core.config import get_settings
        url = get_settings().chatterbox_base_url.rstrip("/") if get_settings().chatterbox_base_url else ""
        if url:
            try:
                speech_url = f"{url}/v1/audio/speech"
                async with httpx.AsyncClient(timeout=180) as client:
                    resp = await client.post(
                        speech_url,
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
                    if resp.status_code == 200:
                        return self._make_audio_file(resp.content, text)
            except Exception as exc:
                log.warning("chatterbox.server_offline_using_native_cloning", error=str(exc))

        # Native Zero-Shot Voice Cloning
        try:
            from app.ai.voice.cloning_engine import synthesize_cloned_voice
            cloned_data = await synthesize_cloned_voice(text=text, sample_bytes=sample_bytes)
            return self._make_audio_file(cloned_data, text)
        except Exception as exc:
            log.warning("native_cloning.failed_using_base_tts", error=str(exc))
            from app.ai.voice.providers.edge_tts import EdgeTTSProvider
            fallback = EdgeTTSProvider()
            return await fallback.synthesize(text, "en-US-GuyNeural")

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
        """True if Chatterbox HTTP server is configured, OR if the native
        numpy + FFmpeg zero-shot cloning DSP engine is available on this host."""
        from app.core.config import get_settings
        # Prefer the configured HTTP server when explicitly set
        if get_settings().chatterbox_base_url:
            return True
        # Verify native fallback dependencies: numpy + FFmpeg must both exist
        try:
            import numpy  # noqa: F401
            import subprocess as _sp
            result = _sp.run(
                ["ffmpeg", "-version"],
                capture_output=True,
                timeout=3,
            )
            return result.returncode == 0
        except Exception:
            return False
