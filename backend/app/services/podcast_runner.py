"""Sync podcast runner for Dramatiq workers."""
from __future__ import annotations

import uuid

from app.ai.podcast.engine import PodcastEngine
from app.core.logging import configure_logging, get_logger
from app.db.sync_session import sync_session_scope
from app.repositories.knowledge import KnowledgeRepository
from app.repositories.podcast import PodcastRepository
from app.repositories.story import StoryRepository
from app.repositories.transcript import TranscriptRepository

log = get_logger("mediaforge.podcast.runner")


class PodcastRunner:
    def __init__(self) -> None:
        self._engine = PodcastEngine()

    def run_generation(self, podcast_id: str, *, supplemental_text: str | None = None) -> None:
        configure_logging()
        pid = uuid.UUID(podcast_id)
        with sync_session_scope() as session:
            podcast_repo = PodcastRepository(session)
            knowledge_repo = KnowledgeRepository(session)
            transcript_repo = TranscriptRepository(session)
            story_repo = StoryRepository(session)

            record = podcast_repo.get_by_id_sync(pid)
            if record is None:
                log.error("podcast.not_found", podcast_id=podcast_id)
                return

            knowledge = None
            transcript_text = None
            if record.knowledge_record_id:
                knowledge = knowledge_repo.get_by_id_sync(record.knowledge_record_id)
                if knowledge and knowledge.transcript_id:
                    transcript = transcript_repo.get_by_id_sync(knowledge.transcript_id)
                    transcript_text = transcript.content if transcript else None

            if knowledge is None:
                from app.models.project import Project
                project = session.get(Project, record.project_id) if record.project_id else None
                if project:
                    extra = f"Project: {project.title}\n{project.description or ''}"
                    supplemental_text = f"{supplemental_text}\n{extra}" if supplemental_text else extra

            story = story_repo.get_by_id_sync(record.story_id) if record.story_id else None

            podcast_repo.mark_processing_sync(record, progress=30)
            try:
                result = self._engine.generate_episode(
                    knowledge_record=knowledge,
                    podcast_format=record.podcast_format,
                    audience=record.audience,
                    template_type=record.template_type,
                    transcript=transcript_text,
                    supplemental_text=supplemental_text,
                    story=story,
                )
                podcast_repo.save_generation_sync(record, result)
                log.info("podcast.generation_complete", podcast_id=podcast_id)
            except Exception as exc:
                podcast_repo.mark_failed_sync(record, str(exc))
                log.exception("podcast.generation_failed", podcast_id=podcast_id)
                raise
