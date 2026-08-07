"""Microsoft Edge Neural TTS provider (High-quality open neural voices)."""
from __future__ import annotations

import tempfile
from pathlib import Path

from app.ai.voice.providers.base import VoiceProvider
from app.ai.voice.providers.kokoro import _estimate_duration_from_text, _estimate_duration_from_wav
from app.ai.voice.schemas import AudioFile
from app.core.errors import ValidationError

# Mapping of standard language/voice names to Edge TTS neural voice IDs
DEFAULT_EDGE_VOICES = {
    "english_male": "en-US-AndrewNeural",
    "english_female": "en-US-AvaNeural",
    "swahili_male": "sw-TZ-DaudiNeural",
    "swahili_female": "sw-KE-RafikiNeural",
    "french_female": "fr-FR-VivienneNeural",
    "french_male": "fr-FR-RemyNeural",
    "arabic_male": "ar-SA-HamedNeural",
    "arabic_female": "ar-SA-ZariyahNeural",
    "amharic_female": "am-ET-MekdesNeural",
    "hausa_male": "ha-NG-SaniNeural",
}


class EdgeTTSProvider(VoiceProvider):
    engine_name = "edge_tts"

    async def synthesize(self, text: str, voice_id: str) -> AudioFile:
        voice = DEFAULT_EDGE_VOICES.get(voice_id.lower(), voice_id)
        if not voice or voice == "default":
            voice = "en-US-AvaNeural"

        try:
            import edge_tts
        except ImportError:
            raise ValidationError(
                "edge-tts library is not installed. Install with `pip install edge-tts`."
            )

        with tempfile.TemporaryDirectory() as tmp_dir:
            out_path = Path(tmp_dir) / "speech.mp3"
            try:
                communicate = edge_tts.Communicate(text, voice)
                await communicate.save(str(out_path))
            except Exception as exc:
                raise ValidationError(f"Edge TTS synthesis failed for voice '{voice}': {exc}") from exc

            if not out_path.exists() or out_path.stat().st_size == 0:
                raise ValidationError("Edge TTS did not produce audio output")

            data = out_path.read_bytes()

        duration = _estimate_duration_from_wav(data) or _estimate_duration_from_text(text)
        return AudioFile(
            data=data,
            format="mp3",
            duration_seconds=duration,
            content_type="audio/mpeg",
        )
