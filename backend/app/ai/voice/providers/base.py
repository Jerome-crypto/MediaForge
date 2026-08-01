"""TTS provider abstraction."""
from __future__ import annotations

from abc import ABC, abstractmethod

from app.ai.voice.schemas import AudioFile


class VoiceProvider(ABC):
    """Open-source TTS engine adapter."""

    engine_name: str

    @abstractmethod
    async def synthesize(self, text: str, voice_id: str) -> AudioFile:
        """Synthesize speech and return raw audio bytes (typically WAV)."""
