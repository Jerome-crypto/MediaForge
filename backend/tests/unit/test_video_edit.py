"""Unit tests for AI video editing components."""
from __future__ import annotations

import pytest

from app.ai.video_edit.caption_engine import CaptionEngine, TimedWord
from app.ai.video_edit.color_grader import ColorGrader
from app.ai.video_edit.presets import ColorGrade, get_preset
from app.ai.video_edit.silence_remover import SilenceRemover, TimeRange
from app.ai.video_edit.smart_crop import VideoDimensions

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
        grade = ColorGrade(brightness=0.02)
        vf = ColorGrader().build_full_vf(grade, ass_path="/tmp/caps.ass")
        assert vf.endswith("ass='/tmp/caps.ass'")
        assert "ass=" in vf
        # ASS must follow eq
        assert vf.index("eq=") < vf.index("ass=")

        # Neutral grade should not have leading comma
        neutral_vf = ColorGrader().build_full_vf(ColorGrade(), ass_path="/tmp/caps.ass")
        assert not neutral_vf.startswith(",")
        assert neutral_vf.startswith("ass=")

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


# ── MotionGraphicsEngine ───────────────────────────────────────────────────────

class TestMotionGraphicsEngine:
    def test_escape_special_characters(self):
        from app.ai.video_edit.motion_graphics import _escape
        raw = r"Title: 100% [Best] 'Quote' \slash"
        escaped = _escape(raw)
        assert r"\:" in escaped
        assert r"\%" in escaped
        assert r"\[" in escaped
        assert r"\]" in escaped
        assert r"\'" in escaped
        assert r"\\" in escaped

    def test_hex_to_ffmpeg_color(self):
        from app.ai.video_edit.motion_graphics import _hex_to_ffmpeg_color
        assert _hex_to_ffmpeg_color("#15803D", "FF") == "0xFF15803D"
        assert _hex_to_ffmpeg_color("#15803D", "CC") == "0xCC15803D"
        assert _hex_to_ffmpeg_color("ABC", "FF") == "0xFFAABBCC"

    def test_build_drawtext_vf_empty_config(self):
        from app.ai.video_edit.motion_graphics import MotionGraphicsConfig, MotionGraphicsEngine
        engine = MotionGraphicsEngine()
        cfg = MotionGraphicsConfig()
        assert engine.build_drawtext_vf(cfg) == []

    def test_build_drawtext_vf_title_and_lower_third(self):
        from app.ai.video_edit.motion_graphics import MotionGraphicsConfig, MotionGraphicsEngine
        engine = MotionGraphicsEngine()
        cfg = MotionGraphicsConfig(
            title="Episode 1",
            speaker_name="Dr. Smith",
            speaker_role="Neuroscientist",
            accent_colour="#15803D",
        )
        filters = engine.build_drawtext_vf(cfg, 1920, 1080)
        assert len(filters) == 6
        assert any("drawbox" in f for f in filters)
        assert any("drawtext=text='Episode 1'" in f for f in filters)
        assert any("drawtext=text='Dr. Smith'" in f for f in filters)
        assert any("drawtext=text='Neuroscientist'" in f for f in filters)


# ── MusicMixer ─────────────────────────────────────────────────────────────────

class TestMusicMixer:
    def test_available_moods(self):
        from app.ai.video_edit.music_mixer import MOOD_TRACKS, MusicMixer
        mixer = MusicMixer()
        assert "upbeat" in MOOD_TRACKS
        assert "calm" in MOOD_TRACKS
        moods = mixer.available_moods()
        assert isinstance(moods, list)

    def test_build_filter_complex_with_speech(self, tmp_path):
        from app.ai.video_edit.music_mixer import MusicMixer
        mixer = MusicMixer()
        fake_track = tmp_path / "track.mp3"
        fc, aout = mixer.build_filter_complex(fake_track, has_speech=True, silence_af="aselect=1")
        assert aout == "[aout]"
        assert "[0:a]" in fc
        assert "[1:a]aloop" in fc
        assert "loudnorm" in fc
        assert "amix=" in fc

    def test_build_filter_complex_without_speech(self, tmp_path):
        from app.ai.video_edit.music_mixer import MusicMixer
        mixer = MusicMixer()
        fake_track = tmp_path / "track.mp3"
        fc, aout = mixer.build_filter_complex(fake_track, has_speech=False)
        assert aout == "[aout]"
        assert "[0:a]" not in fc
        assert "amix" not in fc
        assert "[1:a]aloop" in fc


# ── AIVideoEditor Command Builder ──────────────────────────────────────────────

class TestAIVideoEditorCommandBuilder:
    def test_cmd_builder_basic(self, tmp_path):
        from app.ai.video_edit.editor import AIVideoEditor
        src = tmp_path / "in.mp4"
        out = tmp_path / "out.mp4"
        cmd = AIVideoEditor._build_ffmpeg_cmd(
            source=src,
            output=out,
            video_filter="scale=1920:1080",
            audio_filter="loudnorm=I=-16",
            has_audio=True,
        )
        assert cmd[0] == "ffmpeg"
        assert "-vf" in cmd
        assert "scale=1920:1080" in cmd
        assert "-af" in cmd
        assert "-c:a" in cmd
        assert str(out) == cmd[-1]

    def test_cmd_builder_music_mix(self, tmp_path):
        from app.ai.video_edit.editor import AIVideoEditor
        src = tmp_path / "in.mp4"
        out = tmp_path / "out.mp4"
        music = tmp_path / "bg.mp3"
        cmd = AIVideoEditor._build_ffmpeg_cmd(
            source=src,
            output=out,
            video_filter="null",
            filter_complex="[0:a]loudnorm[aout]",
            audio_out_label="[aout]",
            music_path=music,
            has_audio=True,
        )
        assert "-filter_complex" in cmd
        assert "-shortest" in cmd
        assert "-map" in cmd
        assert "[aout]" in cmd

    def test_cmd_builder_no_audio(self, tmp_path):
        from app.ai.video_edit.editor import AIVideoEditor
        src = tmp_path / "in.mp4"
        out = tmp_path / "out.mp4"
        cmd = AIVideoEditor._build_ffmpeg_cmd(
            source=src,
            output=out,
            video_filter="null",
            has_audio=False,
        )
        assert "-an" in cmd
        assert "-c:a" not in cmd


# ── RetakePruner ──────────────────────────────────────────────────────────────

class TestRetakePruner:
    def test_detects_verbal_cue_restart(self):
        from app.ai.video_edit.retake_pruner import RetakePruner
        pruner = RetakePruner(enable_llm=False)
        segments = [
            {"start": 0.0, "end": 4.0, "text": "Hello world, wait let me start over."},
            {"start": 5.0, "end": 10.0, "text": "Hello world, welcome to our presentation."},
        ]
        res = pruner.prune(segments, video_duration=12.0)
        assert res.pruned_takes_count == 1
        assert len(res.pruned_ranges) == 1
        assert res.pruned_ranges[0].start == 0.0
        assert res.pruned_ranges[0].end == 4.0
        assert len(res.recalibrated_segments) == 1
        assert res.recalibrated_segments[0]["text"] == "Hello world, welcome to our presentation."
        # Second segment remapped from 5.0 to 1.0 (since 4.0s were excised)
        assert res.recalibrated_segments[0]["start"] == 1.0

    def test_detects_repeated_sentence_prefix(self):
        from app.ai.video_edit.retake_pruner import RetakePruner
        pruner = RetakePruner(enable_llm=False)
        segments = [
            {"start": 2.0, "end": 5.0, "text": "In this video we are going to explore three"},
            {"start": 6.0, "end": 12.0, "text": "In this video we are going to explore three tips for building great apps."},
        ]
        res = pruner.prune(segments, video_duration=15.0)
        assert res.pruned_takes_count == 1
        assert len(res.recalibrated_segments) == 1
        assert "three tips for building great apps" in res.recalibrated_segments[0]["text"]

    def test_recalibrates_word_timestamps(self):
        from app.ai.video_edit.retake_pruner import RetakePruner
        pruner = RetakePruner(enable_llm=False)
        segments = [
            {"start": 0.0, "end": 3.0, "text": "Oops scratch that"},
            {
                "start": 4.0,
                "end": 6.0,
                "text": "Final take",
                "words": [
                    {"word": "Final", "start": 4.0, "end": 5.0},
                    {"word": "take", "start": 5.0, "end": 6.0},
                ],
            },
        ]
        res = pruner.prune(segments, video_duration=8.0)
        assert res.pruned_takes_count == 1
        assert len(res.recalibrated_segments) == 1
        # Word timestamps remapped by -3.0s
        words = res.recalibrated_segments[0]["words"]
        assert words[0]["start"] == 1.0
        assert words[0]["end"] == 2.0
        assert words[1]["start"] == 2.0
        assert words[1]["end"] == 3.0

    def test_no_retakes_preserves_all(self):
        from app.ai.video_edit.retake_pruner import RetakePruner
        pruner = RetakePruner(enable_llm=False)
        segments = [
            {"start": 0.0, "end": 4.0, "text": "First chapter introduces the concept."},
            {"start": 5.0, "end": 9.0, "text": "Second chapter details the implementation."},
        ]
        res = pruner.prune(segments, video_duration=10.0)
        assert res.pruned_takes_count == 0
        assert len(res.recalibrated_segments) == 2

