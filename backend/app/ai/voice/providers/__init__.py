"""TTS provider registry."""
from __future__ import annotations

from app.ai.voice.providers.base import VoiceProvider
from app.ai.voice.providers.kokoro import KokoroProvider
from app.ai.voice.providers.piper import PiperProvider
from app.core.errors import ValidationError

_PROVIDERS: dict[str, VoiceProvider] = {
    "kokoro": KokoroProvider(),
    "piper": PiperProvider(),
}


def get_voice_provider(engine: str) -> VoiceProvider:
    provider = _PROVIDERS.get(engine)
    if provider is None:
        raise ValidationError(f"unsupported TTS engine: {engine}")
    return provider
