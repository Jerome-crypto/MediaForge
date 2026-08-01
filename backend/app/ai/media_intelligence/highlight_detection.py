"""Highlight moment detection."""
from __future__ import annotations

from app.ai.media_intelligence.schemas import (
    ActivityPlan,
    HighlightPlan,
    OCRPlan,
    ScenePlan,
    ShotPlan,
    SpeakerPlan,
)


class HighlightDetectionEngine:
    def detect(
        self,
        *,
        scenes: list[ScenePlan],
        shots: list[ShotPlan],
        activities: list[ActivityPlan],
        speakers: list[SpeakerPlan],
        ocr_entries: list[OCRPlan],
        transcript_excerpt: str | None,
    ) -> list[HighlightPlan]:
        highlights: list[HighlightPlan] = []

        for scene in scenes:
            score = 0.0
            reasons: list[str] = []
            if scene.face_count and scene.face_count >= 2:
                score += 0.2
                reasons.append("visible audience engagement")
            if scene.emotion_label in {"celebration", "engagement", "positive"}:
                score += 0.25
                reasons.append(f"{scene.emotion_label} tone")
            if scene.visual_description and len(scene.visual_description) > 40:
                score += 0.15
                reasons.append("rich visual context")

            ocr_hits = [
                entry
                for entry in ocr_entries
                if entry.timestamp_seconds is not None
                and scene.start_seconds <= entry.timestamp_seconds <= scene.end_seconds
            ]
            if ocr_hits:
                score += 0.2
                reasons.append("on-screen messaging")

            if transcript_excerpt and any(
                word in transcript_excerpt.lower()
                for word in ("impact", "success", "important", "breakthrough", "achievement")
            ):
                score += 0.2
                reasons.append("transcript emphasis")

            if score >= 0.45:
                highlights.append(
                    HighlightPlan(
                        start_seconds=scene.start_seconds,
                        end_seconds=scene.end_seconds,
                        title=scene.description or f"Scene {scene.rank}",
                        reason="; ".join(reasons),
                        confidence=min(score, 0.95),
                    )
                )

        if not highlights and scenes:
            first = scenes[0]
            highlights.append(
                HighlightPlan(
                    start_seconds=first.start_seconds,
                    end_seconds=first.end_seconds,
                    title="Opening moment",
                    reason="default opening highlight",
                    confidence=0.5,
                )
            )

        if shots and len(highlights) < 3:
            for shot in shots[:2]:
                highlights.append(
                    HighlightPlan(
                        start_seconds=shot.start_seconds,
                        end_seconds=shot.end_seconds,
                        title=f"Shot {shot.rank}",
                        reason="camera transition",
                        confidence=shot.confidence or 0.5,
                    )
                )

        if activities:
            activity = activities[0]
            highlights.append(
                HighlightPlan(
                    start_seconds=activity.start_seconds,
                    end_seconds=activity.end_seconds,
                    title=activity.activity_type.replace("_", " ").title(),
                    reason=activity.description,
                    confidence=activity.confidence or 0.55,
                )
            )

        if speakers and len(speakers) > 1:
            second = speakers[1]
            highlights.append(
                HighlightPlan(
                    start_seconds=second.start_seconds,
                    end_seconds=second.end_seconds,
                    title=f"{second.speaker_label} segment",
                    reason="speaker change",
                    confidence=0.6,
                )
            )

        deduped: list[HighlightPlan] = []
        seen: set[tuple[float, float]] = set()
        for item in sorted(highlights, key=lambda h: h.confidence or 0, reverse=True):
            key = (round(item.start_seconds, 1), round(item.end_seconds, 1))
            if key in seen:
                continue
            seen.add(key)
            deduped.append(item)
        return deduped[:12]
