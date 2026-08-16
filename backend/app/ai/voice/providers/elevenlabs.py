"""ElevenLabs Voice Cloning & Neural TTS Provider."""
from __future__ import annotations

import io
from pathlib import Path
from typing import Any

import httpx

from app.ai.voice.providers.base import VoiceProvider
from app.ai.voice.providers.kokoro import _estimate_duration_from_text, _estimate_duration_from_wav
from app.ai.voice.schemas import AudioFile
from app.core.config import get_settings
from app.core.errors import ValidationError
from app.core.logging import get_logger

log = get_logger("mediaforge.voice.elevenlabs")

BASE_URL = "https://api.elevenlabs.io/v1"


class ElevenLabsProvider(VoiceProvider):
    engine_name = "elevenlabs"

    def __init__(self, api_key: str | None = None) -> None:
        self._api_key = api_key

    def _get_api_key(self) -> str:
        key = self._api_key or get_settings().elevenlabs_api_key
        if not key:
            raise ValidationError(
                "ElevenLabs API key is not configured. Set ELEVENLABS_API_KEY in .env or settings."
            )
        return key

    async def synthesize(self, text: str, voice_id: str) -> AudioFile:
        """Synthesize speech using ElevenLabs TTS API."""
        api_key = self._get_api_key()
        vid = voice_id or "21m00Tcm4TlvDq8ikWAM"  # Default 'Rachel' voice ID

        url = f"{BASE_URL}/text-to-speech/{vid}"
        headers = {
            "xi-api-key": api_key,
            "Content-Type": "application/json",
            "Accept": "audio/mpeg",
        }
        payload = {
            "text": text,
            "model_id": "eleven_multilingual_v2",
            "voice_settings": {
                "stability": 0.5,
                "similarity_boost": 0.75,
            },
        }

        async with httpx.AsyncClient(timeout=60) as client:
            resp = await client.post(url, json=payload, headers=headers)
            if resp.status_code != 200:
                raise ValidationError(f"ElevenLabs TTS failed ({resp.status_code}): {resp.text}")
            audio_data = resp.content

        duration = _estimate_duration_from_wav(audio_data) or _estimate_duration_from_text(text)
        return AudioFile(
            data=audio_data,
            format="mp3",
            duration_seconds=duration,
            content_type="audio/mpeg",
        )

    async def clone_voice(
        self,
        name: str,
        audio_bytes: bytes,
        filename: str = "sample.wav",
        description: str = "Cloned via MediaForge",
    ) -> dict[str, Any]:
        """Create an Instant Voice Clone on ElevenLabs using an uploaded audio sample."""
        api_key = self._get_api_key()
        url = f"{BASE_URL}/voices/add"
        headers = {
            "xi-api-key": api_key,
        }

        files = [
            ("files", (filename, io.BytesIO(audio_bytes), "audio/mpeg" if filename.endswith(".mp3") else "audio/wav")),
        ]
        data = {
            "name": name,
            "description": description,
        }

        async with httpx.AsyncClient(timeout=90) as client:
            resp = await client.post(url, data=data, files=files, headers=headers)
            if resp.status_code != 200:
                raise ValidationError(f"ElevenLabs voice cloning failed ({resp.status_code}): {resp.text}")
            result = resp.json()
            log.info("elevenlabs.voice_cloned", voice_id=result.get("voice_id"), name=name)
            return result
