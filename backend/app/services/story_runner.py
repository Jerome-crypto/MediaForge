"""Sync storytelling runner for Dramatiq workers."""
from __future__ import annotations

import uuid

from app.ai.storytelling.engine import NarrativeEngine
from app.core.logging import configure_logging, get_logger
from app.db.sync_session import sync_session_scope
from app.repositories.knowledge import KnowledgeRepository
from app.repositories.story import StoryRepository
from app.repositories.transcript import TranscriptRepository

log = get_logger("mediaforge.story.runner")


class StoryRunner:
    def __init__(self) -> None:
        self._engine = NarrativeEngine()

    def run_story_generation(
        self,
        story_id: str,
        *,
        supplemental_text: str | None = None,
        framework_type: str | None = None,
    ) -> None:
        configure_logging()
        sid = uuid.UUID(story_id)
        with sync_session_scope() as session:
            story_repo = StoryRepository(session)
            knowledge_repo = KnowledgeRepository(session)
            transcript_repo = TranscriptRepository(session)

            story = story_repo.get_by_id_sync(sid)
            if story is None:
                log.error("story.not_found", story_id=story_id)
                return
            knowledge = None
            transcript_text = None
            if story.knowledge_record_id:
                knowledge = knowledge_repo.get_by_id_sync(story.knowledge_record_id)
                if knowledge and knowledge.transcript_id:
                    transcript = transcript_repo.get_by_id_sync(knowledge.transcript_id)
                    transcript_text = transcript.content if transcript else None

            if knowledge is None:
                from app.models.project import Project
                project = session.get(Project, story.project_id) if story.project_id else None
                if project:
                    extra = f"Project: {project.title}\n{project.description or ''}"
                    supplemental_text = f"{supplemental_text}\n{extra}" if supplemental_text else extra

            story_repo.mark_processing_sync(story, progress=30)
            try:
                result = self._engine.generate_story(
                    knowledge_record=knowledge,
                    story_type=story.story_type,
                    audience=story.audience,
                    transcript=transcript_text,
                    supplemental_text=supplemental_text,
                    framework_type=framework_type or story.framework_type,
                )
                story_repo.save_generation_sync(story, result)
                log.info("story.generation_complete", story_id=story_id)
            except Exception as exc:
                story_repo.mark_failed_sync(story, str(exc))
                log.exception("story.generation_failed", story_id=story_id)
                raise

    def run_batch_generation(
        self,
        _knowledge_record_id: str,
        story_ids: list[str],
        *,
        supplemental_text: str | None = None,
        framework_type: str | None = None,
    ) -> None:
        configure_logging()
        for story_id in story_ids:
            self.run_story_generation(
                story_id,
                supplemental_text=supplemental_text,
                framework_type=framework_type,
            )
