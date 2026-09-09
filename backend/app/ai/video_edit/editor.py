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
from app.ai.video_edit.presets import EditPreset, get_preset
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

    # ── Public API ─────────────────────────────────────────────────────────────

    def edit(
        self,
        source: Path,
        preset_name: str,
        whisper_segments: list[dict] | None = None,
        remove_silences: bool = True,
        apply_bg_blur: bool | None = None,   # None = use preset default
        target_aspect_ratio: str | None = None,  # None = use preset default
        brand_caption_colour: str | None = None,  # override karaoke colour
        output_path: Path | None = None,
    ) -> EditResult:
        started = time.perf_counter()
        preset = get_preset(preset_name)

        # Optional caption colour override (brand kit)
        if brand_caption_colour:
            from dataclasses import replace
            caption_style = replace(preset.caption, karaoke_colour=brand_caption_colour)
            from dataclasses import replace as dc_replace
            preset = dc_replace(preset, caption=caption_style)

        aspect = target_aspect_ratio or preset.aspect_ratio
        bg_blur = apply_bg_blur if apply_bg_blur is not None else (preset.bg_blur_radius > 0)

        with tempfile.TemporaryDirectory(prefix="mf-edit-") as tmp:
            work = Path(tmp)

            # ── Step 1: Silence removal ────────────────────────────────────────
            silence_vf = ""
            silence_af = ""
            silences_removed = 0
            silences = []
            if remove_silences:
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
            if whisper_segments:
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

            # Color grade (always applied)
            grade_vf = self._grader.build_vf(preset.grade)
            vf_parts.append(grade_vf)

            # ASS captions MUST be last in the vf chain
            if ass_path:
                escaped = str(ass_path).replace("\\", "/").replace(":", "\\:")
                vf_parts.append(f"ass='{escaped}'")

            video_filter = ",".join(vf_parts) if vf_parts else "null"

            # ── Step 5: Audio filter chain ────────────────────────────────────
            af_parts: list[str] = []
            if silence_af:
                af_parts.append(silence_af)
            af_parts.append(
                f"loudnorm=I={preset.target_lufs}:TP=-1.5:LRA=11"
            )
            audio_filter = ",".join(af_parts)

            # ── Step 6: FFmpeg render ─────────────────────────────────────────
            if output_path is None:
                output_path = work.parent / f"edited_{int(time.time())}.mp4"

            cmd = self._build_ffmpeg_cmd(
                source=source,
                output=output_path,
                video_filter=video_filter,
                audio_filter=audio_filter,
            )
            log.info("editor.ffmpeg_start", cmd=" ".join(cmd[:6]))

            try:
                subprocess.run(cmd, check=True, capture_output=True, timeout=1800)
            except subprocess.CalledProcessError as exc:
                stderr = (exc.stderr or b"").decode("utf-8", errors="replace")[-600:]
                log.error("editor.ffmpeg_failed", stderr=stderr)
                raise RuntimeError(f"FFmpeg render failed: {stderr}") from exc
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
    def _build_ffmpeg_cmd(
        source: Path,
        output: Path,
        video_filter: str,
        audio_filter: str,
    ) -> list[str]:
        return [
            "ffmpeg", "-y",
            "-i", str(source),
            "-vf", video_filter,
            "-af", audio_filter,
            "-c:v", "libx264",
            "-preset", "fast",
            "-crf", "20",
            "-c:a", "aac",
            "-b:a", "192k",
            "-pix_fmt", "yuv420p",
            "-movflags", "+faststart",  # web streaming optimised
            str(output),
        ]
