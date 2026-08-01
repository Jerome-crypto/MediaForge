"""Unit tests for OCR engine fallbacks."""
from __future__ import annotations

from pathlib import Path

from app.ai.media_intelligence.ocr import OCREngine


def test_ocr_returns_empty_for_missing_file(tmp_path):
    missing = tmp_path / "missing.jpg"
    assert OCREngine().extract_from_image(missing) == []
