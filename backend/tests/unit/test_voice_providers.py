"""Unit tests for TTS providers."""
from __future__ import annotations

import struct
import sys
import wave
from io import BytesIO
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.ai.voice.providers import get_voice_provider
from app.ai.voice.providers.cloning import VoiceCloningProvider
from app.ai.voice.providers.edge_tts import EdgeTTSProvider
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
async def test_get_voice_provider():
    assert isinstance(get_voice_provider("edge_tts"), EdgeTTSProvider)
    assert isinstance(get_voice_provider("cloning"), VoiceCloningProvider)
    assert isinstance(get_voice_provider("kokoro"), KokoroProvider)
    with pytest.raises(ValidationError):
        get_voice_provider("unknown_engine")


@pytest.mark.asyncio
async def test_edge_tts_provider():
    provider = EdgeTTSProvider()
    mock_edge = MagicMock()
    instance = AsyncMock()
    mock_edge.Communicate.return_value = instance

    async def fake_save(path):
        with open(path, "wb") as f:
            f.write(b"ID3_fake_audio_bytes")

    instance.save = fake_save
    with patch.dict(sys.modules, {"edge_tts": mock_edge}):
        res = await provider.synthesize("Test speech", "english_female")
        assert res.format == "mp3"
        assert res.data == b"ID3_fake_audio_bytes"


@pytest.mark.asyncio
async def test_cloning_provider_fallback():
    provider = VoiceCloningProvider()
    with patch.object(provider._fallback_provider, "synthesize", new_callable=AsyncMock) as mock_synth:
        from app.ai.voice.schemas import AudioFile
        mock_synth.return_value = AudioFile(data=b"audio", format="mp3", duration_seconds=2.0, content_type="audio/mpeg")
        res = await provider.synthesize("Cloning test", "custom_voice_id")
        assert res.data == b"audio"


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
