"""Open-Source Zero-Shot Voice Cloning & Voicebox Provider."""
from __future__ import annotations

import asyncio
import subprocess
import tempfile
from pathlib import Path

import httpx

from app.ai.voice.providers.base import VoiceProvider
from app.ai.voice.providers.edge_tts import EdgeTTSProvider
from app.ai.voice.providers.elevenlabs import ElevenLabsProvider
from app.ai.voice.providers.kokoro import _estimate_duration_from_text, _estimate_duration_from_wav
from app.ai.voice.schemas import AudioFile
from app.core.config import get_settings
from app.core.errors import ValidationError
from app.core.logging import get_logger

log = get_logger("mediaforge.voice.cloning")


class VoiceCloningProvider(VoiceProvider):
    engine_name = "cloning"

    def __init__(self) -> None:
        self._fallback_provider = EdgeTTSProvider()
        self._elevenlabs_provider = ElevenLabsProvider()

    async def synthesize(self, text: str, voice_id: str) -> AudioFile:
        """Synthesize text using Voicebox, ElevenLabs instant clone, or neural fallback."""
        settings = get_settings()

        # 1. ElevenLabs cloned voice or API key active
        if settings.elevenlabs_api_key:
            try:
                clean_vid = voice_id.replace("elevenlabs:", "").replace("eleven_", "")
                return await self._elevenlabs_provider.synthesize(text, clean_vid)
            except Exception as e:
                log.warning("elevenlabs.cloning_synthesis_failed", error=str(e))

        # 2. Open-Source Voicebox HTTP Server endpoint
        voicebox_url = getattr(settings, "voicebox_base_url", None)
        if voicebox_url:
            try:
                return await self._synthesize_voicebox_http(voicebox_url, text, voice_id)
            except Exception as e:
                log.warning("voicebox.http_synthesis_failed", error=str(e))

        # 3. Open-Source Voicebox CLI binary
        voicebox_bin = getattr(settings, "voicebox_binary", None)
        if voicebox_bin:
            try:
                return await asyncio.to_thread(self._synthesize_voicebox_cli, voicebox_bin, text, voice_id)
            except Exception as e:
                log.warning("voicebox.cli_synthesis_failed", error=str(e))

        # 4. High-quality Open-Source Neural TTS reference matching
        return await self._fallback_provider.synthesize(text, voice_id)

    async def _synthesize_voicebox_http(self, base_url: str, text: str, voice_id: str) -> AudioFile:
        url = base_url.rstrip("/") + "/v1/audio/voicebox/synthesize"
        payload = {
            "input": text,
            "voice_id": voice_id,
            "response_format": "wav",
        }
        headers = {}
        api_key = getattr(get_settings(), "voicebox_api_key", None)
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"

        async with httpx.AsyncClient(timeout=180) as client:
            resp = await client.post(url, json=payload, headers=headers)
            resp.raise_for_status()
            data = resp.content

        duration = _estimate_duration_from_wav(data) or _estimate_duration_from_text(text)
        return AudioFile(
            data=data,
            format="wav",
            duration_seconds=duration,
            content_type="audio/wav",
        )

    def _synthesize_voicebox_cli(self, binary: str, text: str, voice_id: str) -> AudioFile:
        with tempfile.TemporaryDirectory() as tmp:
            out_path = Path(tmp) / "output.wav"
            cmd = [binary, "--text", text, "--voice", voice_id, "--output", str(out_path)]
            subprocess.run(cmd, check=True, capture_output=True, text=True)
            if not out_path.exists():
                raise ValidationError("Voicebox binary did not produce output audio")
            data = out_path.read_bytes()

        duration = _estimate_duration_from_wav(data) or _estimate_duration_from_text(text)
        return AudioFile(
            data=data,
            format="wav",
            duration_seconds=duration,
            content_type="audio/wav",
        )
