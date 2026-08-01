"""Sync content generation runner for Dramatiq workers."""
from __future__ import annotations

import uuid

from app.ai.content_studio.engine import ContentGenerationEngine
from app.core.logging import configure_logging, get_logger
from app.db.sync_session import sync_session_scope
from app.models.generated_content import GenerationStatus
from app.repositories.generated_content import GeneratedContentRepository
from app.repositories.knowledge import KnowledgeRepository
from app.repositories.transcript import TranscriptRepository

log = get_logger("mediaforge.content.runner")

JOB_TYPE_MAP = {
    "facebook_post": "facebook_generation_job",
    "linkedin_post": "linkedin_generation_job",
    "x_post": "x_generation_job",
    "instagram_caption": "instagram_generation_job",
    "blog_article": "blog_generation_job",
    "impact_story": "impact_story_job",
    "donor_update": "donor_update_job",
}


class ContentRunner:
    def __init__(self) -> None:
        self._engine = ContentGenerationEngine()

    def run_single_generation(
        self,
        content_id: str,
        *,
        job_type: str | None = None,
    ) -> None:
        configure_logging()
        cid = uuid.UUID(content_id)
        with sync_session_scope() as session:
            content_repo = GeneratedContentRepository(session)
            knowledge_repo = KnowledgeRepository(session)
            transcript_repo = TranscriptRepository(session)

            record = content_repo.get_by_id_sync(cid)
            if record is None:
                log.error("content.record_not_found", content_id=content_id)
                return

            idempotency_key = f"{record.id}:{record.content_type}:{record.tone}"
            log_entry = content_repo.get_or_create_log_sync(
                knowledge_record_id=record.knowledge_record_id,
                job_type=job_type or JOB_TYPE_MAP.get(record.content_type, "content_generation_job"),
                idempotency_key=idempotency_key,
                generated_content_id=record.id,
            )

            if log_entry.status == GenerationStatus.COMPLETED.value and record.status == GenerationStatus.COMPLETED.value:
                log.info("content.generation_idempotent_skip", content_id=content_id)
                return

            knowledge = knowledge_repo.get_by_id_sync(record.knowledge_record_id)
            if knowledge is None:
                content_repo.mark_failed_sync(record, "knowledge record not found")
                log_entry.status = GenerationStatus.FAILED.value
                log_entry.error_message = "knowledge record not found"
                content_repo.update_log_sync(log_entry)
                return

            transcript = transcript_repo.get_by_id_sync(knowledge.transcript_id)
            transcript_text = transcript.content if transcript else None

            content_repo.mark_processing_sync(record, progress=25)
            log_entry.status = GenerationStatus.PROCESSING.value
            log_entry.progress_percent = 25
            content_repo.update_log_sync(log_entry)

            try:
                result = self._engine.generate(
                    knowledge,
                    record.content_type,
                    record.tone,
                    transcript=transcript_text,
                )
                content_repo.save_generation_sync(record, result)
                log_entry.status = GenerationStatus.COMPLETED.value
                log_entry.progress_percent = 100
                log_entry.error_message = None
                content_repo.update_log_sync(log_entry)
                log.info("content.generation_complete", content_id=content_id)
            except Exception as exc:
                content_repo.mark_failed_sync(record, str(exc))
                log_entry.status = GenerationStatus.FAILED.value
                log_entry.error_message = str(exc)
                content_repo.update_log_sync(log_entry)
                log.exception("content.generation_failed", content_id=content_id)
                raise

    def run_batch_generation(
        self,
        knowledge_record_id: str,
        content_types: list[str],
        tone: str,
        content_ids: list[str],
    ) -> None:
        configure_logging()
        if len(content_types) != len(content_ids):
            log.error("content.batch_mismatch", knowledge_record_id=knowledge_record_id)
            return

        for content_id, content_type in zip(content_ids, content_types, strict=True):
            job_type = JOB_TYPE_MAP.get(content_type, "batch_generation_job")
            self.run_single_generation(content_id, job_type=job_type)
