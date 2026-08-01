"""Unit tests for Whisper transcription service."""
from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock, patch

from app.ai.whisper.service import WhisperService


@patch("app.ai.whisper.service._load_local_model")
@patch("app.ai.whisper.service.get_settings")
def test_transcribe_returns_structured_result(
    mock_get_settings: MagicMock,
    mock_load_model: MagicMock,
    tmp_path: Path,
) -> None:
    # Force local whisper path (no Groq key)
    settings = MagicMock()
    settings.whisper_provider = "local"
    mock_get_settings.return_value = settings

    audio = tmp_path / "audio.wav"
    audio.write_bytes(b"audio")

    segment = MagicMock()
    segment.start = 0.0
    segment.end = 2.5
    segment.text = "Hello world"
    segment.avg_logprob = -0.1

    info = MagicMock()
    info.language = "en"
    info.duration = 2.5

    model = MagicMock()
    model.transcribe.return_value = (iter([segment]), info)
    mock_load_model.return_value = model

    result = WhisperService().transcribe(audio)
    assert result.text == "Hello world"
    assert result.language == "en"
    assert result.duration == 2.5
    assert len(result.segments) == 1
    assert "Hello world" in result.to_json()
