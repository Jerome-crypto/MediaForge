"""Silence removal via FFmpeg silencedetect + select filter."""
from __future__ import annotations

import re
import subprocess
from dataclasses import dataclass
from pathlib import Path

from app.core.logging import get_logger

log = get_logger("mediaforge.video_edit.silence")


@dataclass
class TimeRange:
    start: float
    end: float

    @property
    def duration(self) -> float:
        return self.end - self.start


class SilenceRemover:
    """
    Detects silent sections with ffprobe silencedetect filter, then
    returns an FFmpeg `select`+`aselect` filter string that skips them.
    """

    def detect_silences(
        self,
        video_path: Path,
        threshold_db: float = -35.0,
        min_duration_s: float = 0.6,
    ) -> list[TimeRange]:
        """Return list of silent TimeRanges in the video."""
        cmd = [
            "ffmpeg", "-y",
            "-i", str(video_path),
            "-af", f"silencedetect=n={threshold_db}dB:d={min_duration_s}",
            "-f", "null", "-",
        ]
        try:
            result = subprocess.run(
                cmd, capture_output=True, text=True, timeout=120
            )
            return self._parse_silences(result.stderr)
        except (FileNotFoundError, subprocess.TimeoutExpired) as exc:
            log.warning("silence_remover.detect_failed", error=str(exc))
            return []

    def build_select_filter(
        self,
        total_duration: float,
        silences: list[TimeRange],
    ) -> tuple[str, str]:
        """
        Return (video_select_expr, audio_select_expr) for FFmpeg.

        Uses `between(t,start,end)` expressions to keep non-silent segments.
        """
        if not silences:
            return "", ""

        # Compute kept ranges (inverse of silences)
        kept = self._invert_ranges(silences, total_duration)
        if not kept:
            return "", ""

        expr_parts = [
            f"between(t,{r.start:.3f},{r.end:.3f})" for r in kept
        ]
        expr = "+".join(expr_parts)

        video_filter = f"select='{expr}',setpts=N/FRAME_RATE/TB"
        audio_filter = f"aselect='{expr}',asetpts=N/SR/TB"
        return video_filter, audio_filter

    def get_video_duration(self, video_path: Path) -> float:
        """Probe video duration in seconds."""
        cmd = [
            "ffprobe", "-v", "error",
            "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1",
            str(video_path),
        ]
        try:
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
            return float(result.stdout.strip())
        except (FileNotFoundError, subprocess.TimeoutExpired, ValueError):
            return 0.0

    # ── Internals ──────────────────────────────────────────────────────────────

    @staticmethod
    def _parse_silences(stderr: str) -> list[TimeRange]:
        silences: list[TimeRange] = []
        starts = re.findall(r"silence_start:\s*([\d.]+)", stderr)
        ends = re.findall(r"silence_end:\s*([\d.]+)", stderr)
        for s, e in zip(starts, ends, strict=False):
            silences.append(TimeRange(start=float(s), end=float(e)))
        # Handle trailing silence (no silence_end)
        if len(starts) > len(ends):
            silences.append(TimeRange(start=float(starts[-1]), end=float("inf")))
        return silences

    @staticmethod
    def _invert_ranges(silences: list[TimeRange], total: float) -> list[TimeRange]:
        """Return the complement of silence ranges = regions to keep."""
        kept: list[TimeRange] = []
        cursor = 0.0
        for silence in sorted(silences, key=lambda r: r.start):
            if silence.start > cursor + 0.05:
                kept.append(TimeRange(start=cursor, end=silence.start))
            cursor = silence.end
        if cursor < total - 0.05:
            kept.append(TimeRange(start=cursor, end=total))
        return kept
