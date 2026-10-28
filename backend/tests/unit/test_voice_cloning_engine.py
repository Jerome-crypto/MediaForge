"""Tests for the native zero-shot voice cloning engine."""
from __future__ import annotations

import io
import wave
import pytest

from app.ai.voice.cloning_engine import analyze_voice_sample, synthesize_cloned_voice
from app.ai.voice.providers.chatterbox import ChatterboxProvider


def _create_mock_wav(duration_s: float = 0.5, freq_hz: float = 140.0, sample_rate: int = 24000) -> bytes:
    """Generate a clean synthetic sine-wave PCM WAV for testing."""
    import numpy as np

    t = np.linspace(0, duration_s, int(sample_rate * duration_s), endpoint=False)
    samples = (0.5 * np.sin(2 * np.pi * freq_hz * t) * 32767).astype(np.int16)

    bio = io.BytesIO()
    with wave.open(bio, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(samples.tobytes())
    return bio.getvalue()


def test_analyze_voice_sample():
    sample_wav = _create_mock_wav(duration_s=1.0, freq_hz=130.0)
    profile = analyze_voice_sample(sample_wav)

    assert profile is not None
    assert profile.gender in ("male", "female")
    assert 60 <= profile.pitch_hz <= 380


@pytest.mark.asyncio
async def test_chatterbox_provider_is_available():
    assert ChatterboxProvider.is_available() is True


@pytest.mark.asyncio
async def test_synthesize_cloned_voice():
    from unittest.mock import AsyncMock, patch
    from app.ai.voice.schemas import AudioFile

    sample_wav = _create_mock_wav(duration_s=0.5, freq_hz=140.0)
    mock_audio = AudioFile(
        data=sample_wav,
        format="wav",
        duration_seconds=0.5,
        content_type="audio/wav",
    )

    with patch("app.ai.voice.providers.edge_tts.EdgeTTSProvider.synthesize", new_callable=AsyncMock) as mock_synth:
        mock_synth.return_value = mock_audio
        out_bytes = await synthesize_cloned_voice(
            text="Testing zero shot voice synthesis.",
            sample_bytes=sample_wav,
        )
        assert len(out_bytes) > 500
        assert out_bytes[:4] == b"RIFF"
