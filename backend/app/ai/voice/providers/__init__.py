"""TTS provider registry."""
from __future__ import annotations

from app.ai.voice.providers.base import VoiceProvider
from app.ai.voice.providers.chatterbox import ChatterboxProvider
from app.ai.voice.providers.cloning import VoiceCloningProvider
from app.ai.voice.providers.edge_tts import EdgeTTSProvider
from app.ai.voice.providers.elevenlabs import ElevenLabsProvider
from app.ai.voice.providers.kokoro import KokoroProvider
from app.ai.voice.providers.piper import PiperProvider
from app.core.errors import ValidationError

# Provider classes registered by engine name — instantiated lazily on first use
_PROVIDER_CLASSES: dict[str, type[VoiceProvider]] = {
    "edge_tts": EdgeTTSProvider,
    "chatterbox": ChatterboxProvider,
    "cloning": VoiceCloningProvider,
    "elevenlabs": ElevenLabsProvider,
    "kokoro": KokoroProvider,
    "piper": PiperProvider,
}
_provider_cache: dict[str, VoiceProvider] = {}


def get_voice_provider(engine: str) -> VoiceProvider:
    key = engine if (engine and engine != "default") else "edge_tts"
    if key not in _provider_cache:
        cls = _PROVIDER_CLASSES.get(key)
        if cls is None:
            raise ValidationError(f"unsupported voice engine: {key}")
        _provider_cache[key] = cls()
    return _provider_cache[key]
