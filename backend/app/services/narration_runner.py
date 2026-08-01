"""Sync narration runner for Dramatiq workers."""
from __future__ import annotations

import asyncio
import uuid

from app.ai.voice.engine import NarrationEngine
from app.core.logging import configure_logging, get_logger
from app.db.sync_session import sync_session_scope
from app.repositories.voice import NarrationRepository, VoiceRepository

log = get_logger("mediaforge.narration.runner")


class NarrationRunner:
    def __init__(self) -> None:
        self._engine = NarrationEngine()

    def run_generation(self, narration_id: str, output_formats: list[str] | None = None) -> None:
        configure_logging()
        nid = uuid.UUID(narration_id)
        with sync_session_scope() as session:
            narration_repo = NarrationRepository(session)
            voice_repo = VoiceRepository(session)

            record = narration_repo.get_by_id_sync(nid)
            if record is None:
                log.error("narration.not_found", narration_id=narration_id)
                return

            voice = voice_repo.get_by_id_sync(record.voice_id)
            if voice is None:
                narration_repo.mark_failed_sync(record, "voice not found")
                return

            if not record.source_text:
                narration_repo.mark_failed_sync(record, "source text missing")
                return

            narration_repo.mark_processing_sync(record, progress=40)
            try:
                result = asyncio.run(
                    self._engine.generate_narration(
                        voice=voice,
                        text=record.source_text,
                        narration_style=record.narration_style,
                        project_id=record.project_id,
                        narration_id=record.id,
                        output_formats=output_formats or ["wav", "mp3"],
                    )
                )
                narration_repo.save_generation_sync(record, result, voice.id)
                log.info("narration.generation_complete", narration_id=narration_id)
            except Exception as exc:
                narration_repo.mark_failed_sync(record, str(exc))
                log.exception("narration.generation_failed", narration_id=narration_id)
                raise

    def run_voice_preview(self, voice_id: str) -> None:
        configure_logging()
        vid = uuid.UUID(voice_id)
        with sync_session_scope() as session:
            voice_repo = VoiceRepository(session)
            voice = voice_repo.get_by_id_sync(vid)
            if voice is None:
                log.error("voice.not_found", voice_id=voice_id)
                return
            try:
                wav, _stored = asyncio.run(self._engine.generate_preview(voice))
                sample_path = self._engine._audio.store_voice_sample(voice_id=voice.id, audio=wav)
                voice_repo.update_sample_path_sync(voice, sample_path)
                log.info("voice.preview_complete", voice_id=voice_id)
            except Exception as exc:
                log.exception("voice.preview_failed", voice_id=voice_id, error=str(exc))
                raise
