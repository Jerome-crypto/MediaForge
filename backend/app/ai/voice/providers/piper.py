"""Piper TTS provider (lightweight fallback engine)."""
from __future__ import annotations

import asyncio
import subprocess
import tempfile
from pathlib import Path

from app.ai.voice.providers.base import VoiceProvider
from app.ai.voice.providers.kokoro import _estimate_duration_from_text, _estimate_duration_from_wav
from app.ai.voice.schemas import AudioFile
from app.core.config import get_settings
from app.core.errors import ValidationError


class PiperProvider(VoiceProvider):
    engine_name = "piper"

    async def synthesize(self, text: str, voice_id: str) -> AudioFile:
        settings = get_settings()
        if not settings.piper_binary:
            raise ValidationError(
                "Piper TTS is not configured. Set MEDIAFORGE_PIPER_BINARY to the piper executable."
            )
        return await asyncio.to_thread(
            self._synthesize_cli,
            settings.piper_binary,
            settings.piper_voices_dir,
            text,
            voice_id,
        )

    @staticmethod
    def _synthesize_cli(binary: str, voices_dir: str, text: str, voice_id: str) -> AudioFile:
        model_name = voice_id if voice_id.endswith(".onnx") else f"{voice_id}.onnx"
        model_path = Path(voices_dir) / model_name
        if not model_path.exists():
            raise ValidationError(f"Piper voice model not found: {model_path}")

        with tempfile.TemporaryDirectory() as tmp:
            out_path = Path(tmp) / "output.wav"
            cmd = [
                binary,
                "--model",
                str(model_path),
                "--output_file",
                str(out_path),
            ]
            try:
                subprocess.run(
                    cmd,
                    input=text,
                    check=True,
                    capture_output=True,
                    text=True,
                )
            except FileNotFoundError as exc:
                raise ValidationError(f"Piper binary not found: {binary}") from exc
            except subprocess.CalledProcessError as exc:
                raise ValidationError(f"Piper synthesis failed: {exc.stderr}") from exc
            if not out_path.exists():
                raise ValidationError("Piper did not produce an output file")
            data = out_path.read_bytes()

        duration = _estimate_duration_from_wav(data) or _estimate_duration_from_text(text)
        return AudioFile(data=data, format="wav", duration_seconds=duration, content_type="audio/wav")
