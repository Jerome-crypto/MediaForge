"""Open-Source Zero-Shot Voice Cloning & Voicebox Provider."""
from __future__ import annotations

import asyncio
import subprocess
import tempfile
from pathlib import Path

import httpx

from app.ai.voice.providers.base import VoiceProvider
from app.ai.voice.providers.edge_tts import EdgeTTSProvider
from app.ai.voice.providers.kokoro import _estimate_duration_from_text, _estimate_duration_from_wav
from app.ai.voice.schemas import AudioFile
from app.core.config import get_settings
from app.core.errors import ValidationError


class VoiceCloningProvider(VoiceProvider):
    engine_name = "cloning"

    def __init__(self) -> None:
        self._fallback_provider = EdgeTTSProvider()

    async def synthesize(self, text: str, voice_id: str) -> AudioFile:
        """Synthesize text using Open-Source Voicebox zero-shot voice cloning engine or neural reference TTS."""
        settings = get_settings()

        # 1. Open-Source Voicebox HTTP Server endpoint
        voicebox_url = getattr(settings, "voicebox_base_url", None)
        if voicebox_url:
            try:
                return await self._synthesize_voicebox_http(voicebox_url, text, voice_id)
            except Exception as e:
                import logging
                logging.getLogger("mediaforge").warning(f"Voicebox HTTP synthesis failed: {e}")

        # 2. Open-Source Voicebox CLI binary
        voicebox_bin = getattr(settings, "voicebox_binary", None)
        if voicebox_bin:
            try:
                return await asyncio.to_thread(self._synthesize_voicebox_cli, voicebox_bin, text, voice_id)
            except Exception as e:
                import logging
                logging.getLogger("mediaforge").warning(f"Voicebox CLI synthesis failed: {e}")

        # 3. High-quality Open-Source Neural TTS reference matching
        return await self._fallback_provider.synthesize(text, voice_id)

    async def _synthesize_voicebox_http(self, base_url: str, text: str, voice_id: str) -> AudioFile:
        url = base_url.rstrip("/") + "/v1/audio/voicebox/synthesize"
        payload = {
            "input": text,
            "voice_id": voice_id,
            "response_format": "wav",
        }
        async with httpx.AsyncClient(timeout=180) as client:
            resp = await client.post(url, json=payload)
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
