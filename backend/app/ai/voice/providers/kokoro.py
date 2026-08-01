"""Kokoro TTS provider (primary open-source engine)."""
from __future__ import annotations

import asyncio
import subprocess
import tempfile
from pathlib import Path

import httpx

from app.ai.voice.providers.base import VoiceProvider
from app.ai.voice.schemas import AudioFile
from app.core.config import get_settings
from app.core.errors import ValidationError


class KokoroProvider(VoiceProvider):
    engine_name = "kokoro"

    async def synthesize(self, text: str, voice_id: str) -> AudioFile:
        settings = get_settings()
        if settings.kokoro_base_url:
            return await self._synthesize_http(settings.kokoro_base_url, text, voice_id)
        if settings.kokoro_binary:
            return await asyncio.to_thread(self._synthesize_cli, settings.kokoro_binary, text, voice_id)
        raise ValidationError(
            "Kokoro TTS is not configured. Set MEDIAFORGE_KOKORO_BASE_URL or MEDIAFORGE_KOKORO_BINARY."
        )

    async def _synthesize_http(self, base_url: str, text: str, voice_id: str) -> AudioFile:
        url = base_url.rstrip("/") + "/v1/audio/speech"
        async with httpx.AsyncClient(timeout=300) as client:
            response = await client.post(
                url,
                json={"input": text, "voice": voice_id, "response_format": "wav"},
            )
            response.raise_for_status()
            data = response.content
        duration = _estimate_duration_from_wav(data) or _estimate_duration_from_text(text)
        return AudioFile(data=data, format="wav", duration_seconds=duration, content_type="audio/wav")

    @staticmethod
    def _synthesize_cli(binary: str, text: str, voice_id: str) -> AudioFile:
        with tempfile.TemporaryDirectory() as tmp:
            out_path = Path(tmp) / "output.wav"
            cmd = [binary, "--text", text, "--voice", voice_id, "--output", str(out_path)]
            try:
                subprocess.run(cmd, check=True, capture_output=True, text=True)
            except FileNotFoundError as exc:
                raise ValidationError(f"Kokoro binary not found: {binary}") from exc
            except subprocess.CalledProcessError as exc:
                raise ValidationError(f"Kokoro synthesis failed: {exc.stderr}") from exc
            if not out_path.exists():
                raise ValidationError("Kokoro did not produce an output file")
            data = out_path.read_bytes()
        duration = _estimate_duration_from_wav(data) or _estimate_duration_from_text(text)
        return AudioFile(data=data, format="wav", duration_seconds=duration, content_type="audio/wav")


def _estimate_duration_from_text(text: str) -> float:
    words = max(1, len(text.split()))
    return round(words / 2.5, 2)


def _estimate_duration_from_wav(data: bytes) -> float | None:
    try:
        import wave
        from io import BytesIO

        with wave.open(BytesIO(data), "rb") as wf:
            rate = wf.getframerate()
            frames = wf.getnframes()
            if rate:
                return round(frames / rate, 2)
    except Exception:
        return None
    return None
