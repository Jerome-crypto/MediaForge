"""AI Retake Pruner & Semantic Rough Cut Engine.

Detects and eliminates:
1. False starts & retakes (speaker restarting a line or saying it multiple times).
2. Flub cues ("let me restart", "wait cut", "scratch that", "take two", "sorry let me try again").
3. Repetitive sentence prefixes (when the speaker stumbles and re-records the same sentence).
4. Off-topic bloopers and rambling outtakes.

Produces sample-accurate FFmpeg select filters and recalibrates Whisper word timestamps
so downstream karaoke captions stay 100% in sync with the spliced timeline.
"""
from __future__ import annotations

import difflib
import json
import re
from dataclasses import dataclass, field
from typing import Any

from app.core.logging import get_logger

log = get_logger("mediaforge.video_edit.retake_pruner")

# Verbal cues signaling an abandoned take / false start
RETAKE_CUE_PATTERNS = [
    r"\b(let\s+me\s+(start\s+over|restart|try\s+that\s+again|redo|re-say|rephrase))\b",
    r"\b(wait\s+let\s+me|wait\s+no|wait\s+cut|cut\s+that|scratch\s+that)\b",
    r"\b(take\s+(two|three|four|2|3|4))\b",
    r"\b(sorry\s+about\s+that|sorry\s+let\s+me|my\s+bad)\b",
    r"\b(start\s+from\s+the\s+beginning|one\s+more\s+time)\b",
    r"\b(uh+\s+excuse\s+me|hold\s+on\s+a\s+sec)\b",
]

_RETAKE_REGEX = re.compile("|".join(RETAKE_CUE_PATTERNS), re.IGNORECASE)


@dataclass(slots=True)
class TimeRange:
    start: float
    end: float

    @property
    def duration(self) -> float:
        return max(0.0, self.end - self.start)


@dataclass
class RetakePruningResult:
    kept_ranges: list[TimeRange]
    pruned_ranges: list[TimeRange]
    pruned_takes_count: int
    pruned_seconds: float
    recalibrated_segments: list[dict[str, Any]]
    video_filter: str
    audio_filter: str
    prune_reasons: list[str] = field(default_factory=list)


class RetakePruner:
    """
    AI & Heuristic engine to detect and prune duplicate takes and false starts.
    """

    def __init__(self, enable_llm: bool = True) -> None:
        self.enable_llm = enable_llm

    def prune(
        self,
        whisper_segments: list[dict[str, Any]],
        video_duration: float,
    ) -> RetakePruningResult:
        """
        Analyze transcript segments, detect retakes/false starts,
        and generate time-splicing filters + recalibrated subtitle timestamps.
        """
        if not whisper_segments or video_duration <= 0.5:
            full_range = [TimeRange(0.0, video_duration)]
            return RetakePruningResult(
                kept_ranges=full_range,
                pruned_ranges=[],
                pruned_takes_count=0,
                pruned_seconds=0.0,
                recalibrated_segments=whisper_segments,
                video_filter="",
                audio_filter="",
            )

        # 1. Identify which segment indices to prune vs keep
        pruned_indices, reasons = self._identify_pruned_segments(whisper_segments)

        if not pruned_indices:
            log.info("retake_pruner.no_retakes_found", total_segments=len(whisper_segments))
            full_range = [TimeRange(0.0, video_duration)]
            return RetakePruningResult(
                kept_ranges=full_range,
                pruned_ranges=[],
                pruned_takes_count=0,
                pruned_seconds=0.0,
                recalibrated_segments=whisper_segments,
                video_filter="",
                audio_filter="",
            )

        # 2. Build pruned and kept TimeRanges
        pruned_ranges: list[TimeRange] = []
        for idx in sorted(pruned_indices):
            seg = whisper_segments[idx]
            pruned_ranges.append(TimeRange(start=float(seg["start"]), end=float(seg["end"])))

        pruned_ranges = self._merge_ranges(pruned_ranges)
        kept_ranges = self._invert_ranges(pruned_ranges, video_duration)

        if not kept_ranges:
            # Safety fallback: don't delete entire video
            log.warning("retake_pruner.all_pruned_safety_fallback")
            kept_ranges = [TimeRange(0.0, video_duration)]
            pruned_ranges = []
            pruned_indices = set()

        pruned_seconds = sum(r.duration for r in pruned_ranges)

        # 3. Recalibrate Whisper segments to match spliced timeline
        recalibrated_segments = self._recalibrate_segments(
            whisper_segments=whisper_segments,
            kept_indices=[i for i in range(len(whisper_segments)) if i not in pruned_indices],
            kept_ranges=kept_ranges,
        )

        # 4. Build FFmpeg select filters
        video_filter, audio_filter = self._build_select_filters(kept_ranges)

        log.info(
            "retake_pruner.completed",
            pruned_takes=len(pruned_indices),
            pruned_seconds=round(pruned_seconds, 2),
            kept_ranges=len(kept_ranges),
        )

        return RetakePruningResult(
            kept_ranges=kept_ranges,
            pruned_ranges=pruned_ranges,
            pruned_takes_count=len(pruned_indices),
            pruned_seconds=pruned_seconds,
            recalibrated_segments=recalibrated_segments,
            video_filter=video_filter,
            audio_filter=audio_filter,
            prune_reasons=reasons,
        )

    # ── Detection Logic ────────────────────────────────────────────────────────

    def _identify_pruned_segments(
        self, segments: list[dict[str, Any]]
    ) -> tuple[set[int], list[str]]:
        """Identify which segment indices should be pruned using LLM + heuristic fallback."""
        pruned_indices: set[int] = set()
        reasons: list[str] = []

        # Try LLM-based detection first if enabled
        if self.enable_llm:
            try:
                llm_pruned, llm_reasons = self._llm_detect_retakes(segments)
                if llm_pruned:
                    pruned_indices.update(llm_pruned)
                    reasons.extend(llm_reasons)
                    log.info("retake_pruner.llm_detected_retakes", count=len(llm_pruned))
                    return pruned_indices, reasons
            except Exception as exc:
                log.warning("retake_pruner.llm_failed_falling_back_to_heuristic", error=str(exc))

        # Heuristic detection: Cue words & Prefix repetition
        heuristic_pruned, heuristic_reasons = self._heuristic_detect_retakes(segments)
        pruned_indices.update(heuristic_pruned)
        reasons.extend(heuristic_reasons)

        return pruned_indices, reasons

    def _heuristic_detect_retakes(
        self, segments: list[dict[str, Any]]
    ) -> tuple[set[int], list[str]]:
        """Fast, robust local heuristic for cue words and repeated takes."""
        pruned: set[int] = set()
        reasons: list[str] = []
        n = len(segments)

        for i in range(n):
            text_i = (segments[i].get("text") or "").strip()
            clean_i = self._normalize_text(text_i)

            # Check 1: Explicit verbal restart cue
            if _RETAKE_REGEX.search(text_i):
                pruned.add(i)
                reasons.append(f"Segment {i} contained verbal retake cue: '{text_i[:40]}...'")
                continue

            # Check 2: Repeated sentence start (speaker stumbled and restarted in next 1-3 segments)
            words_i = clean_i.split()
            if len(words_i) < 2:
                continue

            # Lookahead up to 3 segments
            for j in range(i + 1, min(i + 4, n)):
                if j in pruned:
                    continue
                text_j = (segments[j].get("text") or "").strip()
                words_j = self._normalize_text(text_j).split()
                if len(words_j) < 2:
                    continue

                # Compare first 3-6 words
                compare_len = min(len(words_i), len(words_j), 6)
                prefix_i = " ".join(words_i[:compare_len])
                prefix_j = " ".join(words_j[:compare_len])

                ratio = difflib.SequenceMatcher(None, prefix_i, prefix_j).ratio()
                if ratio >= 0.72:
                    # Segment i is the earlier failed take; segment j is the new attempt
                    pruned.add(i)
                    reasons.append(
                        f"Segment {i} is an abandoned take restarted at segment {j}: '{prefix_i}' -> '{prefix_j}'"
                    )
                    break

        return pruned, reasons

    def _llm_detect_retakes(
        self, segments: list[dict[str, Any]]
    ) -> tuple[set[int], list[str]]:
        """Invoke OpenAICompatibleProvider to detect complex false starts, repetitions, and bloopers."""
        from app.ai.providers.openai_compatible import OpenAICompatibleProvider

        provider = OpenAICompatibleProvider()
        if not provider._api_key:
            return set(), []

        # Format compact transcript for LLM
        prompt_lines = []
        for idx, s in enumerate(segments):
            prompt_lines.append(f"[{idx}] {s.get('text', '').strip()}")

        transcript_block = "\n".join(prompt_lines[:150])  # Cap at 150 lines to prevent token overflow

        system_prompt = (
            "You are an expert video director and rough-cut editor. "
            "Analyze this timestamped spoken transcript from raw video footage. "
            "Identify segments that should be PRUNED (CUT OUT) because they are:\n"
            "- False starts or retakes (speaker started a sentence, stopped, and said it again better)\n"
            "- Verbal restart cues ('wait let me restart', 'let me re-say that', 'take two', 'sorry')\n"
            "- Stumbles or abandoned sentences\n"
            "Respond ONLY with a valid JSON object matching this schema:\n"
            '{"prune_indices": [0, 3], "reasons": ["false start restarted in 1", "stumble"]}\n'
            "If all segments are good, return: {\"prune_indices\": [], \"reasons\": []}"
        )

        user_content = f"Transcript segments:\n{transcript_block}"

        # Run provider synchronous wrapper or async
        import asyncio

        try:
            loop = asyncio.get_event_loop()
        except RuntimeError:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)

        resp = loop.run_until_complete(
            provider.generate(
                prompt=user_content,
                system_prompt=system_prompt,
                temperature=0.1,
                max_tokens=500,
            )
        )

        # Parse JSON from LLM response
        match = re.search(r"\{.*\}", resp.content, re.DOTALL)
        if not match:
            return set(), []

        data = json.loads(match.group(0))
        prune_indices = set(int(x) for x in data.get("prune_indices", []))
        reasons = [str(r) for r in data.get("reasons", [])]
        return prune_indices, reasons

    # ── Time Recalibration & Filters ───────────────────────────────────────────

    @staticmethod
    def _normalize_text(s: str) -> str:
        s = s.lower()
        s = re.sub(r"[^\w\s]", "", s)
        return " ".join(s.split())

    @staticmethod
    def _merge_ranges(ranges: list[TimeRange]) -> list[TimeRange]:
        if not ranges:
            return []
        sorted_ranges = sorted(ranges, key=lambda r: r.start)
        merged = [sorted_ranges[0]]
        for r in sorted_ranges[1:]:
            last = merged[-1]
            if r.start <= last.end + 0.1:
                merged[-1] = TimeRange(last.start, max(last.end, r.end))
            else:
                merged.append(r)
        return merged

    @staticmethod
    def _invert_ranges(pruned_ranges: list[TimeRange], total_duration: float) -> list[TimeRange]:
        kept: list[TimeRange] = []
        cursor = 0.0
        for p in sorted(pruned_ranges, key=lambda r: r.start):
            if p.start > cursor + 0.05:
                kept.append(TimeRange(cursor, p.start))
            cursor = p.end
        if cursor < total_duration - 0.05:
            kept.append(TimeRange(cursor, total_duration))
        return kept

    @staticmethod
    def _recalibrate_segments(
        whisper_segments: list[dict[str, Any]],
        kept_indices: list[int],
        kept_ranges: list[TimeRange],
    ) -> list[dict[str, Any]]:
        """
        Remap the timestamps of kept subtitle segments and their words to match the new spliced timeline.
        """
        recalibrated: list[dict[str, Any]] = []

        def remap_time(t: float) -> float | None:
            cum_time = 0.0
            for r in kept_ranges:
                if t < r.start:
                    return cum_time
                if r.start <= t <= r.end:
                    return cum_time + (t - r.start)
                cum_time += r.duration
            return cum_time

        for idx in kept_indices:
            seg = whisper_segments[idx]
            old_start = float(seg["start"])
            old_end = float(seg["end"])

            new_start = remap_time(old_start)
            new_end = remap_time(old_end)

            if new_start is None or new_end is None or new_end <= new_start:
                continue

            new_seg: dict[str, Any] = {
                "start": round(new_start, 3),
                "end": round(new_end, 3),
                "text": seg.get("text", ""),
            }

            # Remap individual karaoke words if present
            old_words = seg.get("words")
            if old_words:
                new_words = []
                for w in old_words:
                    w_start = remap_time(float(w["start"]))
                    w_end = remap_time(float(w["end"]))
                    if w_start is not None and w_end is not None and w_end > w_start:
                        new_words.append({
                            "word": w.get("word", ""),
                            "start": round(w_start, 3),
                            "end": round(w_end, 3),
                        })
                new_seg["words"] = new_words

            recalibrated.append(new_seg)

        return recalibrated

    @staticmethod
    def _build_select_filters(kept_ranges: list[TimeRange]) -> tuple[str, str]:
        if not kept_ranges:
            return "", ""
        expr_parts = [f"between(t,{r.start:.3f},{r.end:.3f})" for r in kept_ranges]
        expr = "+".join(expr_parts)
        vf = f"select='{expr}',setpts=N/FRAME_RATE/TB"
        af = f"aselect='{expr}',asetpts=N/SR/TB"
        return vf, af
