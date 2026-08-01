"""Build knowledge context strings for content generation prompts."""
from __future__ import annotations

from app.models.knowledge import KnowledgeRecord


def build_knowledge_context(record: KnowledgeRecord, transcript: str | None = None) -> str:
    sections: list[str] = []

    if transcript:
        sections.append(f"TRANSCRIPT (excerpt):\n{transcript[:8000]}")

    if record.short_summary:
        sections.append(f"SHORT SUMMARY:\n{record.short_summary}")
    if record.medium_summary:
        sections.append(f"MEDIUM SUMMARY:\n{record.medium_summary}")
    if record.detailed_summary:
        sections.append(f"DETAILED SUMMARY:\n{record.detailed_summary[:4000]}")

    if record.audience_profile:
        sections.append(f"AUDIENCE: {record.audience_profile.audience_type}")
    if record.content_intent_record:
        sections.append(f"INTENT: {record.content_intent_record.primary_intent}")

    if record.keywords:
        keywords = ", ".join(k.keyword for k in sorted(record.keywords, key=lambda x: x.rank))
        sections.append(f"KEYWORDS: {keywords}")

    if record.topics:
        topics = ", ".join(t.topic for t in record.topics)
        sections.append(f"TOPICS: {topics}")

    if record.key_takeaways:
        takeaways = "\n".join(f"- {t.takeaway}" for t in sorted(record.key_takeaways, key=lambda x: x.rank))
        sections.append(f"KEY TAKEAWAYS:\n{takeaways}")

    if record.quotes:
        quotes = "\n".join(
            f'- "{q.quote_text}" — {q.speaker or "unknown"}'
            for q in sorted(record.quotes, key=lambda x: x.rank)
        )
        sections.append(f"QUOTES:\n{quotes}")

    if record.insights:
        insights = "\n".join(f"- [{i.insight_type}] {i.content}" for i in record.insights)
        sections.append(f"INSIGHTS:\n{insights}")

    meta = []
    if record.content_type:
        meta.append(f"content_type={record.content_type}")
    if record.sentiment:
        meta.append(f"sentiment={record.sentiment}")
    if record.language:
        meta.append(f"language={record.language}")
    if meta:
        sections.append("METADATA: " + ", ".join(meta))

    return "\n\n".join(sections)
