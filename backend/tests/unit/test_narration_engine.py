"""Unit tests for narration engine."""
from __future__ import annotations

import uuid
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.ai.voice.engine import NarrationEngine
from app.ai.voice.schemas import AudioFile, StoredAudioAsset
from app.models.voice import Voice


@pytest.mark.asyncio
async def test_narration_engine_generates_assets():
    voice = Voice(
        id=uuid.uuid4(),
        name="Narrator",
        language="en",
        gender="male",
        description="Test",
        engine="kokoro",
        engine_voice_id="am_adam",
        profile_type="professional_narrator",
        status="active",
    )
    audio_service = MagicMock()
    audio_service.store_narration_asset.return_value = StoredAudioAsset(
        format="wav",
        storage_path="p/n/out.wav",
        duration_seconds=2.0,
        file_size=100,
        content_type="audio/wav",
    )
    engine = NarrationEngine(audio_service=audio_service)

    with patch("app.ai.voice.engine.get_voice_provider") as mock_get:
        provider = AsyncMock()
        provider.synthesize.return_value = AudioFile(
            data=b"wav", format="wav", duration_seconds=2.0, content_type="audio/wav"
        )
        mock_get.return_value = provider
        result = await engine.generate_narration(
            voice=voice,
            text="Hello world",
            narration_style="normal",
            project_id=uuid.uuid4(),
            narration_id=uuid.uuid4(),
            output_formats=["wav"],
        )

    assert result.source_text == "Hello world"
    assert len(result.assets) == 1
    provider.synthesize.assert_awaited_once()


@pytest.mark.asyncio
async def test_narration_engine_generate_preview():
    voice = Voice(
        id=uuid.uuid4(),
        name="Narrator",
        language="en",
        gender="male",
        description="Test",
        engine="kokoro",
        engine_voice_id="am_adam",
        profile_type="professional_narrator",
        status="active",
    )
    audio_service = MagicMock()
    audio_service.store_voice_preview.return_value = StoredAudioAsset(
        format="preview",
        storage_path="v/preview.wav",
        duration_seconds=2.0,
        file_size=100,
        content_type="audio/wav",
    )
    engine = NarrationEngine(audio_service=audio_service)
    with patch("app.ai.voice.engine.get_voice_provider") as mock_get:
        provider = AsyncMock()
        provider.synthesize.return_value = AudioFile(
            data=b"wav", format="wav", duration_seconds=2.0, content_type="audio/wav"
        )
        mock_get.return_value = provider
        wav, stored = await engine.generate_preview(voice)
    assert wav.format == "wav"
    assert stored.format == "preview"
