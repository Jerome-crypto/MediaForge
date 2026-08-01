"""Unit tests for asset type detection."""
from __future__ import annotations

import pytest

from app.core.errors import ValidationError
from app.models.asset import AssetType
from app.services.asset import AssetService


def test_detect_video_type() -> None:
    assert AssetService._detect_asset_type("video/mp4", "clip.mp4") == AssetType.VIDEO


def test_detect_audio_type() -> None:
    assert AssetService._detect_asset_type("audio/mpeg", "song.mp3") == AssetType.AUDIO


def test_detect_image_type() -> None:
    assert AssetService._detect_asset_type("image/png", "photo.png") == AssetType.IMAGE


def test_detect_document_type() -> None:
    assert AssetService._detect_asset_type("application/pdf", "report.pdf") == AssetType.DOCUMENT


def test_unsupported_type_raises() -> None:
    with pytest.raises(ValidationError):
        AssetService._detect_asset_type("application/x-executable", "malware.exe")
