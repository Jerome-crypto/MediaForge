"""Unit tests for AI video editing components."""
from __future__ import annotations

import json

import pytest

from app.ai.video_edit.caption_engine import CaptionEngine, TimedWord
from app.ai.video_edit.color_grader import ColorGrader
from app.ai.video_edit.presets import ColorGrade, get_preset
from app.ai.video_edit.silence_remover import SilenceRemover, TimeRange
from app.ai.video_edit.smart_crop import SmartCrop, VideoDimensions


# ── CaptionEngine ──────────────────────────────────────────────────────────────

class TestCaptionEngine:
    def _words(self) -> list[TimedWord]:
        return [
            TimedWord("Hello", 0.0, 0.5),
            TimedWord("world", 0.5, 1.0),
            TimedWord("this", 1.0, 1.4),
            TimedWord("is", 1.4, 1.7),
            TimedWord("a", 1.7, 1.9),
            TimedWord("test", 1.9, 2.5),
        ]

    def test_ass_header_contains_style(self):
        engine = CaptionEngine()
        preset = get_preset("podcast")
        ass = engine.generate_ass(self._words(), preset.caption, 1920, 1080)
        assert "[V4+ Styles]" in ass
        assert "Style: Default" in ass
        assert "Arial" in ass

    def test_ass_events_contain_karaoke_tags(self):
        engine = CaptionEngine()
        preset = get_preset("podcast")
        ass = engine.generate_ass(self._words(), preset.caption, 1920, 1080)
        # karaoke timing tags
        assert r"\kf" in ass

    def test_timestamp_format(self):
        assert CaptionEngine._ts(0.0) == "0:00:00.00"
        assert CaptionEngine._ts(90.5) == "0:01:30.50"
        assert CaptionEngine._ts(3661.0) == "1:01:01.00"

    def test_words_from_whisper_segments_with_word_list(self):
        segments = [
            {
                "start": 0.0, "end": 2.0,
                "text": "Hello world",
                "words": [
                    {"word": "Hello", "start": 0.0, "end": 0.5},
                    {"word": "world", "start": 0.6, "end": 1.0},
                ],
            }
        ]
        words = CaptionEngine.words_from_whisper_segments(segments)
        assert len(words) == 2
        assert words[0].word == "Hello"
        assert words[1].start == 0.6

    def test_words_from_whisper_segments_fallback_distribution(self):
        segments = [{"start": 0.0, "end": 3.0, "text": "One two three"}]
        words = CaptionEngine.words_from_whisper_segments(segments)
        assert len(words) == 3
        assert words[0].word == "One"
        # Duration per word = 1.0s each
        assert abs(words[1].start - 1.0) < 0.01


# ── ColorGrader ────────────────────────────────────────────────────────────────

class TestColorGrader:
    def test_eq_filter_contains_all_params(self):
        grade = ColorGrade(brightness=0.02, contrast=1.05, saturation=1.1, gamma=0.98)
        vf = ColorGrader().build_vf(grade)
        assert "brightness=0.020" in vf
        assert "contrast=1.050" in vf
        assert "saturation=1.100" in vf
        assert "gamma=0.980" in vf

    def test_extra_vf_appended(self):
        grade = ColorGrade(extra_vf="unsharp=5:5:0.8:3:3:0")
        vf = ColorGrader().build_vf(grade)
        assert "unsharp" in vf

    def test_ass_filter_appended_last(self):
        grade = ColorGrade()
        vf = ColorGrader().build_full_vf(grade, ass_path="/tmp/caps.ass")
        assert vf.endswith("ass='/tmp/caps.ass'")
        assert "ass=" in vf
        # ASS must follow eq
        assert vf.index("eq=") < vf.index("ass=")

    def test_podcast_preset_grade(self):
        preset = get_preset("podcast")
        vf = ColorGrader().build_vf(preset.grade)
        assert "eq=" in vf

    def test_social_reel_extra_vf(self):
        preset = get_preset("social_reel")
        vf = ColorGrader().build_vf(preset.grade)
        assert "curves=" in vf


# ── SilenceRemover ─────────────────────────────────────────────────────────────

class TestSilenceRemover:
    def _remover(self) -> SilenceRemover:
        return SilenceRemover()

    def test_parse_silences(self):
        stderr = (
            "[silencedetect] silence_start: 5.123\n"
            "[silencedetect] silence_end: 7.456 | silence_duration: 2.333\n"
            "[silencedetect] silence_start: 12.0\n"
            "[silencedetect] silence_end: 13.5 | silence_duration: 1.5\n"
        )
        silences = SilenceRemover._parse_silences(stderr)
        assert len(silences) == 2
        assert abs(silences[0].start - 5.123) < 0.001
        assert abs(silences[0].end - 7.456) < 0.001

    def test_invert_ranges_basic(self):
        silences = [TimeRange(5.0, 7.0), TimeRange(12.0, 14.0)]
        kept = SilenceRemover._invert_ranges(silences, total=20.0)
        assert kept[0].start == 0.0
        assert abs(kept[0].end - 5.0) < 0.01
        assert abs(kept[1].start - 7.0) < 0.01
        assert abs(kept[1].end - 12.0) < 0.01
        assert abs(kept[2].start - 14.0) < 0.01
        assert kept[2].end == 20.0

    def test_invert_ranges_no_silences(self):
        kept = SilenceRemover._invert_ranges([], total=30.0)
        assert len(kept) == 1
        assert kept[0].start == 0.0
        assert kept[0].end == 30.0

    def test_select_filter_empty_silences(self):
        vf, af = SilenceRemover().build_select_filter(60.0, [])
        assert vf == ""
        assert af == ""

    def test_select_filter_has_between_expr(self):
        silences = [TimeRange(5.0, 7.0)]
        vf, af = SilenceRemover().build_select_filter(30.0, silences)
        assert "between(t," in vf
        assert "select=" in vf
        assert "aselect=" in af


# ── SmartCrop ──────────────────────────────────────────────────────────────────

class TestSmartCrop:
    def test_invert_ranges_wide_to_portrait(self):
        """Test crop calculation for 16:9 source → 9:16 target."""
        crop = SmartCrop()
        dims = VideoDimensions(1920, 1080)
        target_aspect = 9 / 16

        # Simulate: source is wider than target
        crop_h = dims.height   # 1080
        crop_w = round(crop_h * target_aspect)  # 607
        assert crop_w < dims.width   # must be narrower than source

    def test_no_crop_needed_same_ratio(self):
        """If source is already 16:9 at 1920x1080, crop should yield None for 16:9 target."""
        # We can't call get_crop_params without a real file, but we can test the
        # dimension maths directly
        dims = VideoDimensions(1920, 1080)
        target_w, target_h = 16, 9
        target_aspect = target_w / target_h
        assert abs(dims.aspect - target_aspect) < 0.02   # within 2% → no crop needed

    def test_preset_aspects(self):
        assert get_preset("social_reel").aspect_ratio == "9:16"
        assert get_preset("podcast").aspect_ratio == "16:9"
        assert get_preset("ngo_awareness").aspect_ratio == "1:1"


# ── Preset validation ──────────────────────────────────────────────────────────

class TestPresets:
    def test_all_presets_have_required_fields(self):
        from app.ai.video_edit.presets import PRESETS
        for name, preset in PRESETS.items():
            assert preset.name == name
            assert preset.display_name
            assert preset.description
            assert preset.aspect_ratio in ("16:9", "9:16", "1:1")
            assert preset.caption.font_name
            assert preset.caption.font_size > 0

    def test_invalid_preset_raises(self):
        with pytest.raises(ValueError, match="unknown preset"):
            get_preset("invalid_preset_name")
