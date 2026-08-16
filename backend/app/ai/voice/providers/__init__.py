"""TTS provider registry."""
from __future__ import annotations

from app.ai.voice.providers.base import VoiceProvider
from app.ai.voice.providers.cloning import VoiceCloningProvider
from app.ai.voice.providers.edge_tts import EdgeTTSProvider
from app.ai.voice.providers.elevenlabs import ElevenLabsProvider
from app.ai.voice.providers.kokoro import KokoroProvider
from app.ai.voice.providers.piper import PiperProvider
from app.core.errors import ValidationError

_PROVIDERS: dict[str, VoiceProvider] = {
    "edge_tts": EdgeTTSProvider(),
    "cloning": VoiceCloningProvider(),
    "elevenlabs": ElevenLabsProvider(),
    "kokoro": KokoroProvider(),
    "piper": PiperProvider(),
}


def get_voice_provider(engine: str) -> VoiceProvider:
    if not engine or engine == "default":
        return _PROVIDERS["edge_tts"]
    provider = _PROVIDERS.get(engine)
    if provider is None:
        raise ValidationError(f"unsupported voice engine: {engine}")
    return provider
