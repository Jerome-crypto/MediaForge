"""Unit tests for audio generation storage."""
from __future__ import annotations

import uuid
from unittest.mock import MagicMock, patch

from app.ai.voice.audio_generation.service import AudioGenerationService
from app.ai.voice.schemas import AudioFile


@patch("app.ai.voice.audio_generation.service.signed_url", return_value="https://minio.test/narration")
@patch("app.ai.voice.audio_generation.service.put_object")
def test_audio_generation_stores_wav(mock_put, _mock_url):
    service = AudioGenerationService()
    audio = AudioFile(data=b"RIFF", format="wav", duration_seconds=1.5, content_type="audio/wav")
    asset = service.store_narration_asset(
        project_id=uuid.uuid4(),
        narration_id=uuid.uuid4(),
        audio=audio,
        audio_format="wav",
    )
    mock_put.assert_called_once()
    assert asset.format == "wav"
    assert asset.download_url == "https://minio.test/narration"


@patch("app.ai.voice.audio_generation.service.signed_url", return_value="https://minio.test/preview")
@patch("app.ai.voice.audio_generation.service.put_object")
def test_audio_generation_stores_preview(mock_put, _mock_url):
    service = AudioGenerationService()
    audio = AudioFile(data=b"RIFF", format="wav", duration_seconds=1.0, content_type="audio/wav")
    asset = service.store_voice_preview(voice_id=uuid.uuid4(), audio=audio)
    mock_put.assert_called_once()
    assert asset.format == "preview"


@patch("app.ai.voice.audio_generation.service.put_object")
def test_audio_generation_stores_voice_sample(mock_put):
    service = AudioGenerationService()
    path = service.store_voice_sample(
        voice_id=uuid.uuid4(),
        audio=AudioFile(data=b"RIFF", format="wav", duration_seconds=1.0, content_type="audio/wav"),
    )
    mock_put.assert_called_once()
    assert path.endswith("/sample.wav")


@patch("app.ai.voice.audio_generation.service.signed_url", return_value="https://minio.test/mp3")
@patch("app.ai.voice.audio_generation.service.put_object")
def test_audio_generation_stores_mp3(mock_put, _mock_url):
    service = AudioGenerationService()
    with patch.object(service, "_to_mp3") as mock_to_mp3:
        mock_to_mp3.return_value = AudioFile(
            data=b"ID3", format="mp3", duration_seconds=2.0, content_type="audio/mpeg"
        )
        asset = service.store_narration_asset(
            project_id=uuid.uuid4(),
            narration_id=uuid.uuid4(),
            audio=AudioFile(data=b"RIFF", format="wav", duration_seconds=2.0, content_type="audio/wav"),
            audio_format="mp3",
        )
    assert asset.format == "mp3"
    mock_put.assert_called_once()
