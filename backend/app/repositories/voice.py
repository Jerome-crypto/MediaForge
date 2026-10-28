"""Voice and narration repository."""
from __future__ import annotations

import uuid

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Session, selectinload

from app.ai.voice.schemas import NarrationGenerationResult
from app.models.voice import (
    AudioAsset,
    Narration,
    NarrationJob,
    NarrationJobType,
    NarrationStatus,
    Voice,
    VoiceStatus,
)

DEFAULT_VOICES: list[dict[str, str]] = [
    {
        "name": "Professional Narrator",
        "language": "en",
        "gender": "male",
        "description": "Professional narrator voice",
        "engine": "kokoro",
        "engine_voice_id": "am_adam",
        "profile_type": "professional_narrator",
    },
    {
        "name": "Warm Storyteller",
        "language": "en",
        "gender": "female",
        "description": "Warm storytelling voice",
        "engine": "kokoro",
        "engine_voice_id": "af_heart",
        "profile_type": "warm_storyteller",
    },
    {
        "name": "Community Leader",
        "language": "en",
        "gender": "female",
        "description": "Community leader voice",
        "engine": "kokoro",
        "engine_voice_id": "af_bella",
        "profile_type": "community_leader",
    },
    {
        "name": "News Reporter",
        "language": "en",
        "gender": "male",
        "description": "News reporter voice",
        "engine": "kokoro",
        "engine_voice_id": "am_michael",
        "profile_type": "news_reporter",
    },
    {
        "name": "Educator",
        "language": "en",
        "gender": "female",
        "description": "Educator voice",
        "engine": "kokoro",
        "engine_voice_id": "af_sarah",
        "profile_type": "educator",
    },
    {
        "name": "Documentary Narrator",
        "language": "en",
        "gender": "male",
        "description": "Documentary narrator voice",
        "engine": "kokoro",
        "engine_voice_id": "am_echo",
        "profile_type": "documentary_narrator",
    },
    {
        "name": "Motivational Speaker",
        "language": "en",
        "gender": "male",
        "description": "Motivational speaker voice",
        "engine": "kokoro",
        "engine_voice_id": "am_fenrir",
        "profile_type": "motivational_speaker",
    },
    {
        "name": "Piper Professional",
        "language": "en",
        "gender": "male",
        "description": "Piper professional narrator",
        "engine": "piper",
        "engine_voice_id": "en_US-lessac-medium",
        "profile_type": "professional_narrator",
    },
]


class VoiceRepository:
    def __init__(self, session: AsyncSession | Session) -> None:
        self._session = session

    async def list_active(self) -> list[Voice]:
        await self._ensure_seed_async()
        stmt = (
            select(Voice)
            .where(Voice.status == VoiceStatus.ACTIVE.value)
            .order_by(Voice.name.asc())
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def get_by_id(self, voice_id: uuid.UUID) -> Voice | None:
        await self._ensure_seed_async()
        result = await self._session.execute(select(Voice).where(Voice.id == voice_id))
        return result.scalar_one_or_none()

    def get_by_id_sync(self, voice_id: uuid.UUID) -> Voice | None:
        self._ensure_seed_sync()
        return self._session.execute(select(Voice).where(Voice.id == voice_id)).scalar_one_or_none()

    async def update_sample_path(self, voice: Voice, sample_path: str) -> Voice:
        voice.sample_path = sample_path
        await self._session.flush()
        await self._session.refresh(voice)
        return voice

    def update_sample_path_sync(self, voice: Voice, sample_path: str) -> Voice:
        voice.sample_path = sample_path
        self._session.flush()
        self._session.refresh(voice)
        return voice

    async def delete(self, voice_id: uuid.UUID) -> None:
        """Hard-delete a voice record by ID."""
        await self._session.execute(delete(Voice).where(Voice.id == voice_id))
        await self._session.flush()

    async def create_custom_voice(
        self,
        name: str,
        language: str = "English",
        gender: str = "Male",
        description: str = "Custom voice profile",
        engine: str = "piper",
        engine_voice_id: str | None = None,
        sample_path: str | None = None,
    ) -> Voice:
        await self._ensure_seed_async()
        voice = Voice(
            name=name,
            language=language,
            gender=gender.lower(),
            description=description,
            engine=engine,
            engine_voice_id=engine_voice_id or f"custom_{uuid.uuid4().hex[:8]}",
            profile_type="custom_voice",
            sample_path=sample_path,
            status=VoiceStatus.ACTIVE.value,
        )
        self._session.add(voice)
        await self._session.flush()
        await self._session.refresh(voice)
        return voice

    async def _ensure_seed_async(self) -> None:
        count = await self._session.scalar(select(func.count()).select_from(Voice))
        if count:
            return
        for row in DEFAULT_VOICES:
            self._session.add(Voice(status=VoiceStatus.ACTIVE.value, **row))
        await self._session.flush()

    def _ensure_seed_sync(self) -> None:
        count = self._session.scalar(select(func.count()).select_from(Voice))
        if count:
            return
        for row in DEFAULT_VOICES:
            self._session.add(Voice(status=VoiceStatus.ACTIVE.value, **row))
        self._session.flush()


class NarrationRepository:
    def __init__(self, session: AsyncSession | Session) -> None:
        self._session = session

    def _load_options(self):
        return (
            selectinload(Narration.voice),
            selectinload(Narration.audio_assets),
            selectinload(Narration.jobs),
        )

    async def get_by_id_for_owner(
        self, narration_id: uuid.UUID, owner_id: uuid.UUID
    ) -> Narration | None:
        from app.models.project import Project

        stmt = (
            select(Narration)
            .options(*self._load_options())
            .join(Project, Narration.project_id == Project.id)
            .where(Narration.id == narration_id, Project.owner_id == owner_id)
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_for_project(self, project_id: uuid.UUID, owner_id: uuid.UUID) -> list[Narration]:
        from app.models.project import Project

        stmt = (
            select(Narration)
            .options(*self._load_options())
            .join(Project, Narration.project_id == Project.id)
            .where(Narration.project_id == project_id, Project.owner_id == owner_id)
            .order_by(Narration.created_at.desc())
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    def get_by_id_sync(self, narration_id: uuid.UUID) -> Narration | None:
        stmt = select(Narration).options(*self._load_options()).where(Narration.id == narration_id)
        return self._session.execute(stmt).scalar_one_or_none()

    async def create_pending(
        self,
        *,
        project_id: uuid.UUID,
        voice_id: uuid.UUID,
        source_type: str,
        narration_style: str,
        source_text: str | None = None,
        story_id: uuid.UUID | None = None,
        podcast_id: uuid.UUID | None = None,
        generated_content_id: uuid.UUID | None = None,
        job_type: str = NarrationJobType.NARRATION_GENERATION.value,
    ) -> Narration:
        record = Narration(
            project_id=project_id,
            voice_id=voice_id,
            source_type=source_type,
            narration_style=narration_style,
            source_text=source_text,
            story_id=story_id,
            podcast_id=podcast_id,
            generated_content_id=generated_content_id,
            status=NarrationStatus.PENDING.value,
            progress_percent=0,
        )
        self._session.add(record)
        await self._session.flush()
        self._session.add(
            NarrationJob(
                narration_id=record.id,
                job_type=job_type,
                status=NarrationStatus.PENDING.value,
                progress_percent=0,
            )
        )
        await self._session.flush()
        await self._session.refresh(record)
        return record

    async def save_generation(
        self, record: Narration, result: NarrationGenerationResult, voice_id: uuid.UUID
    ) -> Narration:
        await self._clear_assets(record.id)
        for asset in result.assets:
            self._session.add(
                AudioAsset(
                    narration_id=record.id,
                    voice_id=voice_id,
                    format=asset.format,
                    storage_path=asset.storage_path,
                    duration_seconds=asset.duration_seconds,
                    file_size=asset.file_size,
                    content_type=asset.content_type,
                )
            )
        record.source_text = result.source_text
        record.status = NarrationStatus.COMPLETED.value
        record.progress_percent = 100
        record.error_message = None
        for job in record.__dict__.get("jobs") or []:
            job.status = NarrationStatus.COMPLETED.value
            job.progress_percent = 100
        await self._session.flush()
        await self._session.refresh(record)
        return record

    async def delete(self, record: Narration) -> None:
        await self._session.delete(record)

    def mark_processing_sync(self, record: Narration, progress: int = 40) -> None:
        record.status = NarrationStatus.PROCESSING.value
        record.progress_percent = progress
        record.error_message = None
        for job in record.jobs:
            job.status = NarrationStatus.PROCESSING.value
            job.progress_percent = progress
        self._session.flush()

    def save_generation_sync(
        self, record: Narration, result: NarrationGenerationResult, voice_id: uuid.UUID
    ) -> Narration:
        self._clear_assets_sync(record.id)
        for asset in result.assets:
            self._session.add(
                AudioAsset(
                    narration_id=record.id,
                    voice_id=voice_id,
                    format=asset.format,
                    storage_path=asset.storage_path,
                    duration_seconds=asset.duration_seconds,
                    file_size=asset.file_size,
                    content_type=asset.content_type,
                )
            )
        record.source_text = result.source_text
        record.status = NarrationStatus.COMPLETED.value
        record.progress_percent = 100
        record.error_message = None
        for job in record.jobs:
            job.status = NarrationStatus.COMPLETED.value
            job.progress_percent = 100
        self._session.flush()
        self._session.refresh(record)
        return record

    def mark_failed_sync(self, record: Narration, error: str) -> None:
        record.status = NarrationStatus.FAILED.value
        record.error_message = error
        for job in record.jobs:
            job.status = NarrationStatus.FAILED.value
            job.error_message = error
        self._session.flush()

    async def _clear_assets(self, narration_id: uuid.UUID) -> None:
        await self._session.execute(delete(AudioAsset).where(AudioAsset.narration_id == narration_id))

    def _clear_assets_sync(self, narration_id: uuid.UUID) -> None:
        self._session.execute(delete(AudioAsset).where(AudioAsset.narration_id == narration_id))
