"""AI Video Editor — main orchestrator. Compiles all processing into a single FFmpeg pass."""
from __future__ import annotations

import subprocess
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path

from app.ai.video_edit.background_processor import BackgroundProcessor
from app.ai.video_edit.caption_engine import CaptionEngine, TimedWord
from app.ai.video_edit.color_grader import ColorGrader
from app.ai.video_edit.motion_graphics import MotionGraphicsConfig, MotionGraphicsEngine
from app.ai.video_edit.music_mixer import MusicMixer
from app.ai.video_edit.presets import get_preset
from app.ai.video_edit.silence_remover import SilenceRemover
from app.ai.video_edit.smart_crop import SmartCrop
from app.core.logging import get_logger

log = get_logger("mediaforge.video_edit.editor")


@dataclass
class EditResult:
    output_path: Path
    duration_seconds: float
    processing_seconds: float
    silences_removed: int
    captions_generated: int


class AIVideoEditor:
    """
    Orchestrates the full AI editing pipeline:
      1. Detect & remove silences
      2. Smart crop to target aspect ratio (face-aware)
      3. Apply color grade
      4. Burn karaoke captions (ASS)
      5. Normalise audio (EBU R128)
      6. Single FFmpeg render pass → output MP4

    All video filters are composed into one -vf chain to avoid quality loss
    from intermediate re-encodes.
    """

    def __init__(self) -> None:
        self._silence = SilenceRemover()
        self._crop = SmartCrop()
        self._grader = ColorGrader()
        self._captions = CaptionEngine()
        self._bg = BackgroundProcessor()
        self._motion = MotionGraphicsEngine()
        self._music = MusicMixer()

    # ── Public API ─────────────────────────────────────────────────────────────

    def edit(
        self,
        source: Path,
        preset_name: str,
        whisper_segments: list[dict] | None = None,
        remove_silences: bool = True,
        apply_bg_blur: bool | None = None,
        target_aspect_ratio: str | None = None,
        brand_caption_colour: str | None = None,
        motion_graphics: MotionGraphicsConfig | None = None,
        music_mood: str | None = None,
        output_path: Path | None = None,
    ) -> EditResult:
        started = time.perf_counter()
        preset = get_preset(preset_name)

        # Always resolve to absolute paths so cwd in subprocess doesn't break input/output resolution
        source = Path(source).resolve()
        if output_path is not None:
            output_path = Path(output_path).resolve()

        # Disable captions if explicitly toggled off
        if brand_caption_colour == "DISABLED":
            whisper_segments = None
        elif brand_caption_colour:
            from dataclasses import replace
            caption_style = replace(preset.caption, karaoke_colour=brand_caption_colour)
            from dataclasses import replace as dc_replace
            preset = dc_replace(preset, caption=caption_style)

        aspect = target_aspect_ratio or preset.aspect_ratio
        bg_blur = bool(apply_bg_blur)

        # Check if source video contains an audio stream
        has_audio = self._has_audio_stream(source)

        with tempfile.TemporaryDirectory(prefix="mf-edit-") as tmp:
            work = Path(tmp)

            # ── Step 1: Silence removal ────────────────────────────────────────
            silence_vf = ""
            silence_af = ""
            silences_removed = 0
            silences = []
            if remove_silences and has_audio:
                duration = self._silence.get_video_duration(source)
                silences = self._silence.detect_silences(
                    source,
                    threshold_db=preset.silence_threshold_db,
                    min_duration_s=preset.silence_min_duration_s,
                )
                silences_removed = len(silences)
                if silences:
                    silence_vf, silence_af = self._silence.build_select_filter(duration, silences)
                    log.info("editor.silences_detected", count=silences_removed)

            # ── Step 2: Smart crop ────────────────────────────────────────────
            crop_vf = ""
            crop_params = self._crop.get_crop_params(source, aspect)
            if crop_params:
                crop_vf = crop_params.to_vf()
                log.info("editor.crop", filter=crop_vf)

            # ── Step 3: Caption ASS file ──────────────────────────────────────
            ass_path: Path | None = None
            word_count = 0
            if whisper_segments and has_audio:
                words: list[TimedWord] = self._captions.words_from_whisper_segments(
                    whisper_segments
                )
                if remove_silences and silences:
                    words = self._captions.adjust_words_for_silences(words, silences)
                word_count = len(words)
                if words:
                    # Determine output resolution for ASS PlayRes
                    from app.ai.video_edit.smart_crop import _OUTPUT_DIMS
                    ow, oh = _OUTPUT_DIMS.get(aspect, (1920, 1080))
                    ass_content = self._captions.generate_ass(
                        words, preset.caption, video_width=ow, video_height=oh
                    )
                    ass_path = work / "captions.ass"
                    ass_path.write_text(ass_content, encoding="utf-8")
                    log.info("editor.captions_generated", words=word_count)

            # ── Step 4: Compose video filter chain ────────────────────────────
            vf_parts: list[str] = []

            if silence_vf:
                vf_parts.append(silence_vf)
            if crop_vf:
                vf_parts.append(crop_vf)
            if bg_blur and preset.bg_blur_radius > 0:
                vf_parts.append(self._bg.build_blur_vf(preset.bg_blur_radius))

            # Color grade (if not neutral)
            grade_vf = self._grader.build_vf(preset.grade)
            if grade_vf:
                vf_parts.append(grade_vf)

            # Motion graphics (drawtext/drawbox) — after grade, before captions
            if motion_graphics and not motion_graphics.is_empty():
                from app.ai.video_edit.smart_crop import _OUTPUT_DIMS
                ow, oh = _OUTPUT_DIMS.get(aspect, (1920, 1080))
                mg_filters = self._motion.build_drawtext_vf(motion_graphics, ow, oh)
                vf_parts.extend(mg_filters)

            # ASS captions MUST be last in the vf chain
            if ass_path:
                vf_parts.append(f"ass={ass_path.name}")

            video_filter = ",".join(vf_parts) if vf_parts else "null"

            # ── Step 5: Audio / music ─────────────────────────────────────────
            music_path: Path | None = None
            filter_complex: str | None = None
            audio_out_label: str | None = None
            audio_filter: str | None = None

            if music_mood and music_mood not in ("none", ""):
                music_path = self._music.get_music_path(music_mood)

            if music_path:
                # Build filter_complex — handles silence removal + loudnorm + amix
                filter_complex, audio_out_label = self._music.build_filter_complex(
                    music_path, silence_af=silence_af, has_speech=has_audio
                )
                audio_filter = None
            elif has_audio:
                af_parts: list[str] = []
                if silence_af:
                    af_parts.append(silence_af)
                af_parts.append(f"loudnorm=I={preset.target_lufs}:TP=-1.5:LRA=11")
                audio_filter = ",".join(af_parts)

            # ── Step 6: FFmpeg render ─────────────────────────────────────────
            if output_path is None:
                output_path = (work.parent / f"edited_{int(time.time())}.mp4").resolve()

            cmd = self._build_ffmpeg_cmd(
                source=source,
                output=output_path,
                video_filter=video_filter,
                audio_filter=audio_filter,
                filter_complex=filter_complex,
                audio_out_label=audio_out_label,
                music_path=music_path,
                has_audio=has_audio,
            )
            log.info("editor.ffmpeg_start", cmd=" ".join(cmd[:6]), music=bool(music_path), graphics=bool(motion_graphics and not motion_graphics.is_empty()))

            try:
                subprocess.run(cmd, check=True, capture_output=True, timeout=1800, cwd=str(work))
            except subprocess.CalledProcessError as exc:
                stderr = (exc.stderr or b"").decode("utf-8", errors="replace")
                log.error("editor.ffmpeg_failed", stderr=stderr[-3000:], full_cmd=" ".join(cmd))
                raise RuntimeError(f"FFmpeg render failed: {stderr[-2000:]}") from exc
            except FileNotFoundError as exc:
                raise RuntimeError("ffmpeg not found on PATH") from exc

            elapsed = time.perf_counter() - started
            duration = self._silence.get_video_duration(output_path)
            log.info("editor.done", seconds=f"{elapsed:.1f}", output=str(output_path))

            return EditResult(
                output_path=output_path,
                duration_seconds=duration,
                processing_seconds=elapsed,
                silences_removed=silences_removed,
                captions_generated=word_count,
            )

    # ── FFmpeg command builder ─────────────────────────────────────────────────

    @staticmethod
    def _has_audio_stream(path: Path) -> bool:
        """Return True if media file contains at least one audio stream."""
        cmd = [
            "ffprobe", "-v", "error",
            "-select_streams", "a:0",
            "-show_entries", "stream=codec_type",
            "-of", "default=noprint_wrappers=1:nokey=1",
            str(path),
        ]
        try:
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
            return bool(result.stdout.strip())
        except Exception:
            return False

    @staticmethod
    def _build_ffmpeg_cmd(
        source: Path,
        output: Path,
        video_filter: str,
        audio_filter: str | None = None,
        filter_complex: str | None = None,
        audio_out_label: str | None = None,
        music_path: Path | None = None,
        has_audio: bool = True,
    ) -> list[str]:
        cmd = ["ffmpeg", "-y", "-i", str(source)]

        if music_path:
            cmd += ["-i", str(music_path)]

        cmd += ["-vf", video_filter]

        if filter_complex and audio_out_label:
            # Music mix path: use filter_complex + map audio output label
            cmd += ["-filter_complex", filter_complex]
            cmd += ["-map", "0:v", "-map", audio_out_label, "-shortest"]
        elif audio_filter:
            cmd += ["-af", audio_filter]

        cmd += [
            "-c:v", "libx264",
            "-preset", "fast",
            "-crf", "20",
        ]

        if music_path or (has_audio and audio_filter):
            cmd += [
                "-c:a", "aac",
                "-b:a", "192k",
            ]
        elif not has_audio and not music_path:
            cmd += ["-an"]

        cmd += [
            "-pix_fmt", "yuv420p",
            "-movflags", "+faststart",
            str(output),
        ]
        return cmd
