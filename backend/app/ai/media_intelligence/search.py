"""Media search across transcript, OCR, and visual metadata."""
from __future__ import annotations

from dataclasses import dataclass

from app.ai.media_intelligence.schemas import MediaAnalysisResult


@dataclass(slots=True)
class SearchHit:
    source: str
    timestamp_seconds: float | None
    title: str
    snippet: str
    score: float


class MediaSearchEngine:
    def search(
        self,
        query: str,
        result: MediaAnalysisResult,
        *,
        transcript_excerpt: str | None = None,
        knowledge_summary: str | None = None,
    ) -> list[SearchHit]:
        terms = [part.lower() for part in query.split() if len(part) > 2]
        if not terms:
            return []

        hits: list[SearchHit] = []

        if transcript_excerpt:
            self._match_text(
                hits,
                source="transcript",
                title="Transcript",
                text=transcript_excerpt,
                terms=terms,
                timestamp_seconds=0.0,
            )

        if knowledge_summary:
            self._match_text(
                hits,
                source="knowledge",
                title="Knowledge summary",
                text=knowledge_summary,
                terms=terms,
                timestamp_seconds=0.0,
            )

        for scene in result.scenes:
            text = " ".join(
                filter(
                    None,
                    [scene.description, scene.visual_description],
                )
            )
            self._match_text(
                hits,
                source="visual",
                title=scene.description or f"Scene {scene.rank}",
                text=text,
                terms=terms,
                timestamp_seconds=scene.start_seconds,
            )

        for entry in result.ocr_entries:
            self._match_text(
                hits,
                source="ocr",
                title="On-screen text",
                text=entry.detected_text,
                terms=terms,
                timestamp_seconds=entry.timestamp_seconds,
            )

        for activity in result.activities:
            text = f"{activity.activity_type} {activity.description or ''}"
            self._match_text(
                hits,
                source="activity",
                title=activity.activity_type.replace("_", " ").title(),
                text=text,
                terms=terms,
                timestamp_seconds=activity.start_seconds,
            )

        for entity in result.entities:
            text = f"{entity.entity_type} {entity.label}"
            self._match_text(
                hits,
                source="entity",
                title=entity.label,
                text=text,
                terms=terms,
                timestamp_seconds=entity.timestamp_seconds,
            )

        hits.sort(key=lambda item: item.score, reverse=True)
        return hits[:25]

    @staticmethod
    def _match_text(
        hits: list[SearchHit],
        *,
        source: str,
        title: str,
        text: str,
        terms: list[str],
        timestamp_seconds: float | None,
    ) -> None:
        lowered = text.lower()
        matches = sum(1 for term in terms if term in lowered)
        if matches == 0:
            return
        score = matches / len(terms)
        snippet = text[:200]
        hits.append(
            SearchHit(
                source=source,
                timestamp_seconds=timestamp_seconds,
                title=title,
                snippet=snippet,
                score=score,
            )
        )
