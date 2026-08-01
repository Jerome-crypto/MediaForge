"""Speaker segment detection from transcript content."""
from __future__ import annotations

import re

from app.ai.media_intelligence.schemas import SpeakerPlan


class SpeakerAnalysisEngine:
    _speaker_pattern = re.compile(r"^(?:speaker\s*([a-z0-9]+)|([A-Z][a-z]+)):\s*", re.MULTILINE)

    def detect_speakers(
        self,
        transcript_text: str | None,
        *,
        duration_seconds: float | None,
    ) -> list[SpeakerPlan]:
        if not transcript_text or not transcript_text.strip():
            return []

        duration = duration_seconds or 300.0
        labeled = list(self._speaker_pattern.finditer(transcript_text))
        if labeled:
            return self._from_labels(transcript_text, labeled, duration)

        paragraphs = [p.strip() for p in transcript_text.split("\n\n") if p.strip()]
        if len(paragraphs) <= 1:
            return [
                SpeakerPlan(
                    speaker_label="Speaker A",
                    start_seconds=0.0,
                    end_seconds=duration,
                    segment_count=1,
                )
            ]

        segment = duration / len(paragraphs)
        speakers: list[SpeakerPlan] = []
        for idx, _paragraph in enumerate(paragraphs):
            label = f"Speaker {chr(65 + (idx % 26))}"
            start = idx * segment
            end = min((idx + 1) * segment, duration)
            speakers.append(
                SpeakerPlan(
                    speaker_label=label,
                    start_seconds=start,
                    end_seconds=end,
                    segment_count=1,
                )
            )
        return self._merge_adjacent(speakers)

    def _from_labels(self, text: str, matches: list[re.Match], duration: float) -> list[SpeakerPlan]:
        positions = [match.start() for match in matches] + [len(text)]
        speakers: list[SpeakerPlan] = []
        for idx, match in enumerate(matches):
            label_token = match.group(1) or match.group(2) or "A"
            label = f"Speaker {label_token.upper()}"
            start_ratio = match.start() / max(len(text), 1)
            end_ratio = positions[idx + 1] / max(len(text), 1)
            speakers.append(
                SpeakerPlan(
                    speaker_label=label,
                    start_seconds=start_ratio * duration,
                    end_seconds=end_ratio * duration,
                    segment_count=1,
                )
            )
        return self._merge_adjacent(speakers)

    @staticmethod
    def _merge_adjacent(speakers: list[SpeakerPlan]) -> list[SpeakerPlan]:
        if not speakers:
            return []
        merged: list[SpeakerPlan] = [speakers[0]]
        for speaker in speakers[1:]:
            last = merged[-1]
            if speaker.speaker_label == last.speaker_label:
                merged[-1] = SpeakerPlan(
                    speaker_label=last.speaker_label,
                    start_seconds=last.start_seconds,
                    end_seconds=speaker.end_seconds,
                    segment_count=last.segment_count + speaker.segment_count,
                )
            else:
                merged.append(speaker)
        return merged
