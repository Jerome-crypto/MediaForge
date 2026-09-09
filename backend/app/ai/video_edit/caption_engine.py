"""ASS caption engine — word-by-word karaoke subtitle generation."""
from __future__ import annotations

import re
from dataclasses import dataclass

from app.ai.video_edit.presets import CaptionStyle


@dataclass
class TimedWord:
    word: str
    start: float   # seconds
    end: float     # seconds


@dataclass
class CaptionLine:
    words: list[TimedWord]

    @property
    def start(self) -> float:
        return self.words[0].start

    @property
    def end(self) -> float:
        return self.words[-1].end


class CaptionEngine:
    """
    Converts Whisper word-level timestamps into an ASS subtitle file
    with animated karaoke word-highlight captions.

    ASS format supports per-word \\k timing tags — each word flips to the
    karaoke_colour as it is spoken, creating the viral word-pop effect.
    """

    def generate_ass(
        self,
        words: list[TimedWord],
        style: CaptionStyle,
        video_width: int = 1920,
        video_height: int = 1080,
    ) -> str:
        lines = self._group_into_lines(words, style)
        header = self._build_header(style, video_width, video_height)
        events = self._build_events(lines, style)
        return header + events

    # ── Grouping ───────────────────────────────────────────────────────────────

    def _group_into_lines(
        self, words: list[TimedWord], style: CaptionStyle
    ) -> list[CaptionLine]:
        """Group words into caption lines by word count, respecting max_lines."""
        lines: list[CaptionLine] = []
        chunk: list[TimedWord] = []

        for word in words:
            chunk.append(word)
            if len(chunk) >= style.words_per_line:
                lines.append(CaptionLine(words=chunk))
                chunk = []

        if chunk:
            lines.append(CaptionLine(words=chunk))

        return lines

    # ── ASS Header ─────────────────────────────────────────────────────────────

    def _build_header(
        self, style: CaptionStyle, width: int, height: int
    ) -> str:
        bold_flag = "-1" if style.bold else "0"
        return (
            "[Script Info]\n"
            "ScriptType: v4.00+\n"
            "WrapStyle: 0\n"
            f"PlayResX: {width}\n"
            f"PlayResY: {height}\n"
            "ScaledBorderAndShadow: yes\n"
            "\n"
            "[V4+ Styles]\n"
            "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, "
            "OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, "
            "ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, "
            "Alignment, MarginL, MarginR, MarginV, Encoding\n"
            f"Style: Default,{style.font_name},{style.font_size},"
            f"{style.primary_colour},{style.karaoke_colour},"
            f"{style.outline_colour},{style.back_colour},"
            f"{bold_flag},0,0,0,"
            f"100,100,0,0,1,{style.outline},{style.shadow},"
            f"{style.alignment},20,20,{style.margin_v},1\n"
            "\n"
            "[Events]\n"
            "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"
        )

    # ── Events ─────────────────────────────────────────────────────────────────

    def _build_events(self, lines: list[CaptionLine], style: CaptionStyle) -> str:
        rows: list[str] = []
        for line in lines:
            start_ts = self._ts(line.start)
            end_ts = self._ts(line.end)
            text = self._karaoke_text(line.words)
            rows.append(
                f"Dialogue: 0,{start_ts},{end_ts},Default,,0,0,0,,{text}"
            )
        return "\n".join(rows) + "\n"

    def _karaoke_text(self, words: list[TimedWord]) -> str:
        """Build \\k-tagged karaoke text. \\k unit = centiseconds."""
        parts: list[str] = []
        for word in words:
            duration_cs = max(1, round((word.end - word.start) * 100))
            clean = self._clean_word(word.word)
            parts.append(f"{{\\kf{duration_cs}}}{clean}")
        return " ".join(parts)

    # ── Helpers ────────────────────────────────────────────────────────────────

    @staticmethod
    def _ts(seconds: float) -> str:
        """Format seconds as ASS timestamp h:mm:ss.cc"""
        cs = round(seconds * 100)
        h = cs // 360000
        cs %= 360000
        m = cs // 6000
        cs %= 6000
        s = cs // 100
        cs %= 100
        return f"{h}:{m:02d}:{s:02d}.{cs:02d}"

    @staticmethod
    def _clean_word(word: str) -> str:
        """Strip leading/trailing punctuation that looks odd when highlighted."""
        return re.sub(r"[{}\[\]\\]", "", word).strip()

    # ── Factory from Whisper segments ─────────────────────────────────────────

    @staticmethod
    def words_from_whisper_segments(segments: list[dict]) -> list[TimedWord]:
        """
        Build TimedWord list from Groq Whisper verbose_json segments.
        Each segment may optionally contain a 'words' list with per-word timings.
        Falls back to distributing segment time evenly across words.
        """
        result: list[TimedWord] = []
        for seg in segments:
            seg_start = float(seg.get("start", 0))
            seg_end = float(seg.get("end", seg_start + 1))
            word_entries = seg.get("words") or []

            if word_entries:
                for w in word_entries:
                    result.append(
                        TimedWord(
                            word=str(w.get("word", "")).strip(),
                            start=float(w.get("start", seg_start)),
                            end=float(w.get("end", seg_end)),
                        )
                    )
            else:
                # Distribute evenly
                raw_words = str(seg.get("text", "")).split()
                if not raw_words:
                    continue
                dur = (seg_end - seg_start) / len(raw_words)
                for i, w in enumerate(raw_words):
                    result.append(
                        TimedWord(
                            word=w,
                            start=seg_start + i * dur,
                            end=seg_start + (i + 1) * dur,
                        )
                    )
        return result

    @staticmethod
    def adjust_words_for_silences(words: list[TimedWord], silences: list) -> list[TimedWord]:
        """
        Shifts caption word timestamps backwards by the total duration of
        dead-air silences removed prior to each word, keeping subtitles
        in perfect sync after silence trimming.
        """
        if not silences or not words:
            return words

        sorted_silences = sorted(silences, key=lambda s: getattr(s, "start", 0))
        adjusted: list[TimedWord] = []

        for word in words:
            # Sum duration of silences that ended before or overlap this word's start
            silence_before = 0.0
            for s in sorted_silences:
                s_start = getattr(s, "start", 0.0)
                s_end = getattr(s, "end", 0.0)
                if s_start < word.start:
                    silence_before += min(s_end, word.start) - s_start

            new_start = max(0.0, word.start - silence_before)
            new_end = max(new_start + 0.05, word.end - silence_before)
            adjusted.append(TimedWord(word=word.word, start=new_start, end=new_end))

        return adjusted

