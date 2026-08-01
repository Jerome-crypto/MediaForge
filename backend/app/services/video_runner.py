"""Sync story video runner for Dramatiq workers."""
from __future__ import annotations

import json
import uuid

from sqlalchemy import select

from app.ai.video_studio.engine import StoryVideoEngine
from app.core.logging import configure_logging, get_logger
from app.db.sync_session import sync_session_scope
from app.models.asset import Asset
from app.repositories.story import StoryRepository
from app.repositories.video import VideoProjectRepository
from app.repositories.voice import NarrationRepository

log = get_logger("mediaforge.video.runner")


class VideoProjectRunner:
    def __init__(self) -> None:
        self._engine = StoryVideoEngine()

    def run_generation(self, video_project_id: str) -> None:
        configure_logging()
        vid = uuid.UUID(video_project_id)
        with sync_session_scope() as session:
            video_repo = VideoProjectRepository(session)
            story_repo = StoryRepository(session)
            narration_repo = NarrationRepository(session)

            record = video_repo.get_by_id_sync(vid)
            if record is None:
                log.error("video.not_found", video_project_id=video_project_id)
                return

            story = story_repo.get_by_id_sync(record.story_id)
            if story is None:
                video_repo.mark_failed_sync(record, "story not found")
                return

            narration = None
            if record.narration_id:
                narration = narration_repo.get_by_id_sync(record.narration_id)

            assets = list(
                session.execute(select(Asset).where(Asset.project_id == record.project_id)).scalars().all()
            )

            video_repo.mark_processing_sync(record, progress=40)
            try:
                aspect_ratios = json.loads(record.aspect_ratios_json)
                brand = json.loads(record.brand_json) if record.brand_json else None
                result = self._engine.generate_video(
                    project_id=record.project_id,
                    video_project_id=record.id,
                    story=story,
                    assets=assets,
                    template_type=record.template_type,
                    aspect_ratios=aspect_ratios,
                    resolution=record.resolution,
                    narration=narration,
                    brand=brand,
                )
                video_repo.save_generation_sync(record, result)
                log.info("video.generation_complete", video_project_id=video_project_id)
            except Exception as exc:
                video_repo.mark_failed_sync(record, str(exc))
                log.exception("video.generation_failed", video_project_id=video_project_id)
                raise
