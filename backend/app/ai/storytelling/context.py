"""Build storytelling context from knowledge and source materials."""
from __future__ import annotations

from app.models.knowledge import KnowledgeRecord


def build_story_context(
    record: KnowledgeRecord | None = None,
    *,
    transcript: str | None = None,
    supplemental_text: str | None = None,
) -> str:
    sections: list[str] = []
    if transcript:
        sections.append(f"TRANSCRIPT (excerpt):\n{transcript[:9000]}")
    if supplemental_text:
        sections.append(f"SUPPLEMENTAL MATERIAL:\n{supplemental_text[:6000]}")

    if record is not None:
        if record.short_summary:
            sections.append(f"SHORT SUMMARY:\n{record.short_summary}")
        if record.medium_summary:
            sections.append(f"MEDIUM SUMMARY:\n{record.medium_summary}")
        if record.detailed_summary:
            sections.append(f"DETAILED SUMMARY:\n{record.detailed_summary[:5000]}")

        if record.content_type:
            sections.append(f"CONTENT TYPE: {record.content_type}")
        if record.sentiment:
            sections.append(f"SENTIMENT: {record.sentiment}")
        if record.language:
            sections.append(f"LANGUAGE: {record.language}")

        if record.audience_profile:
            sections.append(f"AUDIENCE PROFILE: {record.audience_profile.audience_type}")
        if record.content_intent_record:
            sections.append(f"PRIMARY INTENT: {record.content_intent_record.primary_intent}")

        if record.key_takeaways:
            sections.append(
                "KEY TAKEAWAYS:\n"
                + "\n".join(
                    f"- {item.takeaway}" for item in sorted(record.key_takeaways, key=lambda x: x.rank)
                )
            )
        if record.insights:
            sections.append(
                "INSIGHTS:\n" + "\n".join(f"- [{i.insight_type}] {i.content}" for i in record.insights)
            )
        if record.quotes:
            sections.append(
                "EXISTING QUOTES:\n"
                + "\n".join(
                    f'- "{q.quote_text}" — {q.speaker or "unknown"}'
                    for q in sorted(record.quotes, key=lambda x: x.rank)
                )
            )
    return "\n\n".join(sections)
