"""Unit tests for FFmpeg audio extraction."""
from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from app.ai.ffmpeg.service import FFmpegService, SUPPORTED_VIDEO_EXTENSIONS
from app.core.errors import ValidationError


def test_validate_video_rejects_unsupported() -> None:
    service = FFmpegService()
    with pytest.raises(ValidationError):
        service.validate_video("clip.avi")


def test_validate_video_accepts_mp4() -> None:
    FFmpegService().validate_video("clip.mp4")


@pytest.mark.parametrize("ext", sorted(SUPPORTED_VIDEO_EXTENSIONS))
def test_supported_extensions(ext: str) -> None:
    FFmpegService().validate_video(f"file{ext}")


@patch("app.ai.ffmpeg.service.subprocess.run")
def test_extract_audio_success(mock_run: MagicMock, tmp_path: Path) -> None:
    video = tmp_path / "video.mp4"
    video.write_bytes(b"fake")
    wav = tmp_path / "video.wav"
    wav.write_bytes(b"wavdata")

    def side_effect(cmd, **kwargs):
        if cmd[0] == "ffmpeg":
            wav.touch()
        return MagicMock(stdout="10.5\n", returncode=0)

    mock_run.side_effect = side_effect
    service = FFmpegService()
    result = service.extract_audio(video, wav)
    assert result.wav_path == wav
