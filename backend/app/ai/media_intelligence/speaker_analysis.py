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
        whisper_segments: list[dict] | None = None,
    ) -> list[SpeakerPlan]:
        if not transcript_text or not transcript_text.strip():
            return []

        duration = duration_seconds or 300.0
        labeled = list(self._speaker_pattern.finditer(transcript_text))
        if labeled:
            return self._from_labels(transcript_text, labeled, duration)

        if whisper_segments and len(whisper_segments) > 1:
            return self._from_whisper_timing(whisper_segments, duration)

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

    def _from_whisper_timing(
        self, whisper_segments: list[dict], duration: float
    ) -> list[SpeakerPlan]:
        """Detect conversational turns based on conversational pauses (>1.4s silence gap) and questions."""
        turns: list[SpeakerPlan] = []
        current_speaker_idx = 0
        turn_start = whisper_segments[0].get("start", 0.0)
        turn_end = whisper_segments[0].get("end", turn_start + 1.0)
        seg_count = 1

        for i in range(1, len(whisper_segments)):
            prev_seg = whisper_segments[i - 1]
            curr_seg = whisper_segments[i]

            prev_end = prev_seg.get("end", 0.0)
            curr_start = curr_seg.get("start", prev_end)
            curr_end = curr_seg.get("end", curr_start + 1.0)
            gap = curr_start - prev_end
            prev_text = prev_seg.get("text", "").strip()

            # A turn switch occurs if there is a silence pause >= 1.4s, or a question mark ends the statement
            is_turn_switch = (gap >= 1.4) or (prev_text.endswith("?") and gap >= 0.6)

            if is_turn_switch:
                turns.append(
                    SpeakerPlan(
                        speaker_label=f"Speaker {chr(65 + (current_speaker_idx % 26))}",
                        start_seconds=turn_start,
                        end_seconds=min(turn_end, duration),
                        segment_count=seg_count,
                    )
                )
                current_speaker_idx = (current_speaker_idx + 1) % 2
                turn_start = curr_start
                turn_end = curr_end
                seg_count = 1
            else:
                turn_end = max(turn_end, curr_end)
                seg_count += 1

        turns.append(
            SpeakerPlan(
                speaker_label=f"Speaker {chr(65 + (current_speaker_idx % 26))}",
                start_seconds=turn_start,
                end_seconds=min(turn_end, duration),
                segment_count=seg_count,
            )
        )
        return self._merge_adjacent(turns)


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
