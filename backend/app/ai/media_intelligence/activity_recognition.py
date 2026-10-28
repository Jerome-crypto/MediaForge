"""Activity classification from visual and transcript signals."""
from __future__ import annotations

from app.ai.media_intelligence.schemas import ActivityPlan, OCRPlan, ScenePlan


ACTIVITY_KEYWORDS: dict[str, tuple[str, ...]] = {
    "interview": ("interview", "conversation", "speaker", "question"),
    "training": ("training", "workshop", "skills", "learn", "session"),
    "meeting": ("meeting", "discussion", "agenda", "committee"),
    "presentation": ("presentation", "slides", "speaker", "lecture"),
    "celebration": ("celebration", "award", "ceremony", "applause"),
    "demonstration": ("demonstration", "demo", "showcase"),
    "field_visit": ("field", "visit", "site", "community"),
    "community_event": ("community", "event", "gathering", "members"),
}


class ActivityRecognitionEngine:
    def classify(
        self,
        scenes: list[ScenePlan],
        *,
        filename: str,
        ocr_entries: list[OCRPlan],
        transcript_excerpt: str | None,
    ) -> list[ActivityPlan]:
        haystack = " ".join(
            [
                filename.lower(),
                transcript_excerpt or "",
                " ".join(entry.detected_text.lower() for entry in ocr_entries),
                " ".join(scene.visual_description or "" for scene in scenes).lower(),
            ]
        )
        activities: list[ActivityPlan] = []
        for activity_type, keywords in ACTIVITY_KEYWORDS.items():
            # First check for scene-specific visual detections
            matching_scenes = [
                s for s in scenes
                if any(k in (s.visual_description or "").lower() for k in keywords)
            ]
            if matching_scenes:
                activities.append(
                    ActivityPlan(
                        activity_type=activity_type,
                        start_seconds=matching_scenes[0].start_seconds,
                        end_seconds=matching_scenes[-1].end_seconds,
                        confidence=0.85,
                        description=f"Detected {activity_type.replace('_', ' ')} in scenes",
                    )
                )
            elif any(keyword in haystack for keyword in keywords):
                target_scene = scenes[0] if scenes else None
                if target_scene is None:
                    continue
                activities.append(
                    ActivityPlan(
                        activity_type=activity_type,
                        start_seconds=target_scene.start_seconds,
                        end_seconds=scenes[-1].end_seconds if scenes else target_scene.end_seconds,
                        confidence=0.6,
                        description=f"Detected {activity_type.replace('_', ' ')} context",
                    )
                )
        if not activities and scenes:
            activities.append(
                ActivityPlan(
                    activity_type="community_event",
                    start_seconds=scenes[0].start_seconds,
                    end_seconds=scenes[-1].end_seconds,
                    confidence=0.5,
                    description="General community media content",
                )
            )
        return activities
