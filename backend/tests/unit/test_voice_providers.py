"""Unit tests for TTS providers."""
from __future__ import annotations

import struct
import wave
from io import BytesIO
from unittest.mock import AsyncMock, patch

import pytest

from app.ai.voice.providers.kokoro import KokoroProvider
from app.ai.voice.providers.piper import PiperProvider
from app.core.errors import ValidationError


def _fake_wav() -> bytes:
    buffer = BytesIO()
    with wave.open(buffer, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(22050)
        wf.writeframes(struct.pack("<h", 0) * 22050)
    return buffer.getvalue()


@pytest.mark.asyncio
async def test_kokoro_provider_http():
    provider = KokoroProvider()
    fake = _fake_wav()
    with patch("app.ai.voice.providers.kokoro.httpx.AsyncClient") as mock_client:
        response = AsyncMock()
        response.content = fake
        response.raise_for_status = lambda: None
        mock_client.return_value.__aenter__.return_value.post = AsyncMock(return_value=response)
        with patch("app.ai.voice.providers.kokoro.get_settings") as mock_settings:
            mock_settings.return_value.kokoro_base_url = "http://localhost:8880"
            mock_settings.return_value.kokoro_binary = ""
            result = await provider.synthesize("Hello world", "am_adam")
    assert result.format == "wav"
    assert len(result.data) > 0


@pytest.mark.asyncio
async def test_kokoro_provider_not_configured():
    provider = KokoroProvider()
    with patch("app.ai.voice.providers.kokoro.get_settings") as mock_settings:
        mock_settings.return_value.kokoro_base_url = ""
        mock_settings.return_value.kokoro_binary = ""
        with pytest.raises(ValidationError):
            await provider.synthesize("Hello", "am_adam")


@pytest.mark.asyncio
async def test_piper_provider_not_configured():
    provider = PiperProvider()
    with patch("app.ai.voice.providers.piper.get_settings") as mock_settings:
        mock_settings.return_value.piper_binary = ""
        with pytest.raises(ValidationError):
            await provider.synthesize("Hello", "en_US-lessac-medium")
