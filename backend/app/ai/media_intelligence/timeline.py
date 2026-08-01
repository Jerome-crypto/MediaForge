"""Unified media timeline builder."""
from __future__ import annotations

from app.ai.media_intelligence.schemas import (
    ActivityPlan,
    HighlightPlan,
    MediaAnalysisResult,
    OCRPlan,
    ScenePlan,
    SpeakerPlan,
    TimelineEntryPlan,
)


class TimelineBuilder:
    def build(
        self,
        result: MediaAnalysisResult,
        *,
        transcript_excerpt: str | None,
    ) -> list[TimelineEntryPlan]:
        entries: list[TimelineEntryPlan] = []
        rank = 0

        if transcript_excerpt:
            entries.append(
                TimelineEntryPlan(
                    timestamp_seconds=0.0,
                    entry_type="transcript",
                    title="Transcript",
                    content=transcript_excerpt[:500],
                    rank=rank,
                )
            )
            rank += 1

        for scene in result.scenes:
            entries.append(
                TimelineEntryPlan(
                    timestamp_seconds=scene.start_seconds,
                    entry_type="scene",
                    title=scene.description or f"Scene {scene.rank}",
                    content=scene.visual_description,
                    metadata={
                        "end_seconds": scene.end_seconds,
                        "face_count": scene.face_count,
                        "emotion": scene.emotion_label,
                    },
                    rank=rank,
                )
            )
            rank += 1

        for speaker in result.speakers:
            entries.append(
                TimelineEntryPlan(
                    timestamp_seconds=speaker.start_seconds,
                    entry_type="speaker",
                    title=speaker.speaker_label,
                    content=f"{speaker.start_seconds:.1f}s – {speaker.end_seconds:.1f}s",
                    metadata={"segment_count": speaker.segment_count},
                    rank=rank,
                )
            )
            rank += 1

        for activity in result.activities:
            entries.append(
                TimelineEntryPlan(
                    timestamp_seconds=activity.start_seconds,
                    entry_type="activity",
                    title=activity.activity_type.replace("_", " ").title(),
                    content=activity.description,
                    metadata={"end_seconds": activity.end_seconds},
                    rank=rank,
                )
            )
            rank += 1

        for ocr in result.ocr_entries:
            entries.append(
                TimelineEntryPlan(
                    timestamp_seconds=ocr.timestamp_seconds or 0.0,
                    entry_type="ocr",
                    title="On-screen text",
                    content=ocr.detected_text,
                    metadata={"confidence": ocr.confidence},
                    rank=rank,
                )
            )
            rank += 1

        for scene in result.scenes:
            if scene.visual_description:
                entries.append(
                    TimelineEntryPlan(
                        timestamp_seconds=scene.start_seconds,
                        entry_type="visual",
                        title="Visual description",
                        content=scene.visual_description,
                        rank=rank,
                    )
                )
                rank += 1

        for highlight in result.highlights:
            entries.append(
                TimelineEntryPlan(
                    timestamp_seconds=highlight.start_seconds,
                    entry_type="highlight",
                    title=highlight.title,
                    content=highlight.reason,
                    metadata={"confidence": highlight.confidence},
                    rank=rank,
                )
            )
            rank += 1

        return sorted(entries, key=lambda item: (item.timestamp_seconds, item.rank))
