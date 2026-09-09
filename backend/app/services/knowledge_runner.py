"""Sync knowledge pipeline runner for Dramatiq workers."""
from __future__ import annotations

import json
import uuid

import httpx

from app.ai.knowledge.service import KnowledgeGenerationService
from app.core.logging import configure_logging, get_logger
from app.db.sync_session import sync_session_scope
from app.models.asset import Asset
from app.models.knowledge import KnowledgeStatus
from app.repositories.knowledge import KnowledgeRepository
from app.repositories.transcript import TranscriptRepository
from app.storage.minio import GENERATED_BUCKET, put_object

log = get_logger("mediaforge.knowledge.runner")


class KnowledgeRunner:
    def __init__(self) -> None:
        self._generator = KnowledgeGenerationService()

    def run_full_generation(self, transcript_id: str) -> None:
        configure_logging()
        tid = uuid.UUID(transcript_id)
        with sync_session_scope() as session:
            transcript_repo = TranscriptRepository(session)
            knowledge_repo = KnowledgeRepository(session)
            transcript = transcript_repo.get_by_id_sync(tid)
            if transcript is None or not transcript.content:
                log.error("knowledge.transcript_missing", transcript_id=transcript_id)
                return

            asset = session.get(Asset, transcript.asset_id)
            record = knowledge_repo.get_by_transcript_sync(tid)
            if record is None:
                record = knowledge_repo.create_pending_sync(
                    asset_id=transcript.asset_id,
                    project_id=transcript.project_id,
                    transcript_id=transcript.id,
                )

            record.status = KnowledgeStatus.PROCESSING.value
            record.progress_percent = 85
            record.error_message = None
            knowledge_repo.update_sync(record)
            transcript.progress_percent = 85
            transcript_repo.update_sync(transcript)

            try:
                profile = self._generator.generate_full(
                    transcript.content, language=transcript.language
                )
                knowledge_repo.save_profile_sync(record, profile)

                transcript.progress_percent = 100
                if asset:
                    asset.processing_status = "completed"
                transcript_repo.update_sync(transcript)

                key = f"{record.project_id}/{record.id}/knowledge.json"
                put_object(
                    GENERATED_BUCKET,
                    key,
                    json.dumps(
                        {
                            "short_summary": profile.short_summary,
                            "medium_summary": profile.medium_summary,
                            "keywords": profile.keywords,
                            "topics": [{"name": t.name, "is_primary": t.is_primary} for t in profile.topics],
                            "audience_type": profile.audience_type,
                            "content_intent": profile.content_intent,
                        },
                        ensure_ascii=False,
                    ).encode("utf-8"),
                    "application/json",
                )
                log.info("knowledge.generation_complete", transcript_id=transcript_id)
            except httpx.HTTPStatusError as exc:
                knowledge_repo.mark_failed_sync(record, str(exc))
                if asset:
                    asset.processing_status = "failed"
                transcript.error_message = str(exc)
                transcript_repo.update_sync(transcript)
                if exc.response.status_code == 401:
                    # Permanent auth failure — do NOT re-raise, no point retrying
                    log.error(
                        "knowledge.generation_failed_auth",
                        transcript_id=transcript_id,
                        status=401,
                    )
                    return
                log.exception("knowledge.generation_failed", transcript_id=transcript_id)
                raise
            except Exception as exc:
                knowledge_repo.mark_failed_sync(record, str(exc))
                if asset:
                    asset.processing_status = "failed"
                transcript.error_message = str(exc)
                transcript_repo.update_sync(transcript)
                log.exception("knowledge.generation_failed", transcript_id=transcript_id)
                raise

    def run_regeneration(self, knowledge_id: str, components: list[str]) -> None:
        configure_logging()
        kid = uuid.UUID(knowledge_id)
        with sync_session_scope() as session:
            knowledge_repo = KnowledgeRepository(session)
            transcript_repo = TranscriptRepository(session)
            record = knowledge_repo.get_by_id_sync(kid)
            if record is None:
                log.error("knowledge.record_not_found", knowledge_id=knowledge_id)
                return

            transcript = transcript_repo.get_by_id_sync(record.transcript_id)
            if transcript is None or not transcript.content:
                knowledge_repo.mark_failed_sync(record, "transcript content unavailable")
                return

            record.status = KnowledgeStatus.PROCESSING.value
            knowledge_repo.update_sync(record)

            try:
                content = transcript.content
                from app.ai.knowledge.schemas import KnowledgeProfile, KnowledgeTopic

                profile = KnowledgeProfile(
                    short_summary=record.short_summary or "",
                    medium_summary=record.medium_summary or "",
                    detailed_summary=record.detailed_summary or "",
                    sentiment=record.sentiment or "neutral",
                    content_type=record.content_type or "other",
                    language=record.language or "en",
                    audience_type=(
                        record.audience_profile.audience_type
                        if record.audience_profile
                        else "general"
                    ),
                    content_intent=(
                        record.content_intent_record.primary_intent
                        if record.content_intent_record
                        else "inform"
                    ),
                    complexity_level=record.complexity_level or "intermediate",
                    audience_level=record.audience_level or "intermediate",
                )

                if "summary" in components:
                    summaries = self._generator.regenerate_summary(content)
                    profile.short_summary = summaries["short_summary"]
                    profile.medium_summary = summaries["medium_summary"]
                    profile.detailed_summary = summaries["detailed_summary"]

                if "keywords" in components:
                    profile.keywords = self._generator.regenerate_keywords(content)

                if "topics" in components:
                    profile.topics = self._generator.regenerate_topics(content)

                if "entities" in components:
                    profile.entities = self._generator.regenerate_entities(content)

                if "classification" in components:
                    cls = self._generator.regenerate_classification(content)
                    profile.sentiment = cls.get("sentiment", profile.sentiment)
                    profile.content_type = cls.get("content_type", profile.content_type)
                    profile.audience_type = cls.get("audience_type", profile.audience_type)
                    profile.content_intent = cls.get("content_intent", profile.content_intent)
                    profile.complexity_level = cls.get("complexity_level", profile.complexity_level)
                    profile.audience_level = cls.get("audience_level", profile.audience_level)

                if "insights" in components:
                    full = self._generator.generate_full(content, language=transcript.language)
                    profile.key_takeaways = full.key_takeaways
                    profile.frequently_mentioned_ideas = full.frequently_mentioned_ideas
                    profile.action_items = full.action_items
                    profile.recommendations = full.recommendations
                    profile.important_quotes = full.important_quotes

                if record.keywords and "keywords" not in components:
                    profile.keywords = [k.keyword for k in sorted(record.keywords, key=lambda x: x.rank)]
                if record.topics and "topics" not in components:
                    profile.topics = [
                        KnowledgeTopic(name=t.topic, is_primary=t.is_primary)
                        for t in record.topics
                    ]

                knowledge_repo.save_profile_sync(record, profile)
                log.info("knowledge.regeneration_complete", knowledge_id=knowledge_id)
            except Exception as exc:
                knowledge_repo.mark_failed_sync(record, str(exc))
                log.exception("knowledge.regeneration_failed", knowledge_id=knowledge_id)
                raise
