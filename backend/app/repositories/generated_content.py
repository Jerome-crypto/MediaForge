"""Generated content repository."""
from __future__ import annotations

import json
import uuid

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Session, selectinload

from app.ai.content_studio.schemas import GenerationResult, VersionResult
from app.models.generated_content import (
    ContentVersion,
    GeneratedContent,
    GenerationLog,
    GenerationStatus,
)


class GeneratedContentRepository:
    def __init__(self, session: AsyncSession | Session) -> None:
        self._session = session

    def _load_options(self):
        return (
            selectinload(GeneratedContent.versions),
            selectinload(GeneratedContent.generation_logs),
        )

    async def get_by_id_for_owner(
        self, content_id: uuid.UUID, owner_id: uuid.UUID
    ) -> GeneratedContent | None:
        from app.models.project import Project

        stmt = (
            select(GeneratedContent)
            .options(*self._load_options())
            .join(Project, GeneratedContent.project_id == Project.id)
            .where(GeneratedContent.id == content_id, Project.owner_id == owner_id)
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_for_project(
        self, project_id: uuid.UUID, owner_id: uuid.UUID
    ) -> list[GeneratedContent]:
        from app.models.project import Project

        stmt = (
            select(GeneratedContent)
            .options(*self._load_options())
            .join(Project, GeneratedContent.project_id == Project.id)
            .where(GeneratedContent.project_id == project_id, Project.owner_id == owner_id)
            .order_by(GeneratedContent.created_at.desc())
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    def get_by_id_sync(self, content_id: uuid.UUID) -> GeneratedContent | None:
        stmt = (
            select(GeneratedContent)
            .options(*self._load_options())
            .where(GeneratedContent.id == content_id)
        )
        return self._session.execute(stmt).scalar_one_or_none()

    def find_existing_sync(
        self,
        *,
        knowledge_record_id: uuid.UUID,
        content_type: str,
        tone: str,
    ) -> GeneratedContent | None:
        stmt = (
            select(GeneratedContent)
            .options(*self._load_options())
            .where(
                GeneratedContent.knowledge_record_id == knowledge_record_id,
                GeneratedContent.content_type == content_type,
                GeneratedContent.tone == tone,
            )
            .order_by(GeneratedContent.created_at.desc())
            .limit(1)
        )
        return self._session.execute(stmt).scalar_one_or_none()

    async def create_pending(
        self,
        *,
        project_id: uuid.UUID,
        knowledge_record_id: uuid.UUID | None = None,
        content_type: str,
        tone: str,
    ) -> GeneratedContent:
        record = GeneratedContent(
            project_id=project_id,
            knowledge_record_id=knowledge_record_id,
            content_type=content_type,
            tone=tone,
            status=GenerationStatus.PENDING.value,
            progress_percent=0,
        )
        self._session.add(record)
        await self._session.flush()
        await self._session.refresh(record)
        return record

    async def save_generation(
        self,
        record: GeneratedContent,
        result: GenerationResult,
    ) -> GeneratedContent:
        await self._session.execute(
            delete(ContentVersion).where(ContentVersion.generated_content_id == record.id)
        )
        for version in result.versions:
            self._session.add(
                ContentVersion(
                    generated_content_id=record.id,
                    version=version.version,
                    title=version.title,
                    content=version.content,
                    metadata_json=json.dumps(version.metadata) if version.metadata else None,
                )
            )
        record.status = GenerationStatus.COMPLETED.value
        record.progress_percent = 100
        record.error_message = None
        await self._session.flush()
        await self._session.refresh(record)
        return record

    async def update(self, record: GeneratedContent) -> None:
        await self._session.flush()
        await self._session.refresh(record)

    def create_pending_sync(
        self,
        *,
        project_id: uuid.UUID,
        knowledge_record_id: uuid.UUID | None = None,
        content_type: str,
        tone: str,
    ) -> GeneratedContent:
        record = GeneratedContent(
            project_id=project_id,
            knowledge_record_id=knowledge_record_id,
            content_type=content_type,
            tone=tone,
            status=GenerationStatus.PENDING.value,
            progress_percent=0,
        )
        self._session.add(record)
        self._session.flush()
        self._session.refresh(record)
        return record

    def save_generation_sync(
        self,
        record: GeneratedContent,
        result: GenerationResult,
    ) -> GeneratedContent:
        self._session.execute(
            delete(ContentVersion).where(ContentVersion.generated_content_id == record.id)
        )
        for version in result.versions:
            self._session.add(
                ContentVersion(
                    generated_content_id=record.id,
                    version=version.version,
                    title=version.title,
                    content=version.content,
                    metadata_json=json.dumps(version.metadata) if version.metadata else None,
                )
            )
        record.status = GenerationStatus.COMPLETED.value
        record.progress_percent = 100
        record.error_message = None
        self._session.flush()
        self._session.refresh(record)
        return record

    def mark_processing_sync(self, record: GeneratedContent, progress: int = 50) -> None:
        record.status = GenerationStatus.PROCESSING.value
        record.progress_percent = progress
        record.error_message = None
        self._session.flush()

    def mark_failed_sync(self, record: GeneratedContent, error: str) -> None:
        record.status = GenerationStatus.FAILED.value
        record.error_message = error
        self._session.flush()

    def update_sync(self, record: GeneratedContent) -> None:
        self._session.flush()
        self._session.refresh(record)

    async def delete(self, record: GeneratedContent) -> None:
        await self._session.delete(record)

    def delete_sync(self, record: GeneratedContent) -> None:
        self._session.delete(record)
        self._session.flush()

    def get_or_create_log_sync(
        self,
        *,
        knowledge_record_id: uuid.UUID,
        job_type: str,
        idempotency_key: str,
        generated_content_id: uuid.UUID | None = None,
    ) -> GenerationLog:
        stmt = select(GenerationLog).where(GenerationLog.idempotency_key == idempotency_key)
        existing = self._session.execute(stmt).scalar_one_or_none()
        if existing is not None:
            return existing

        log = GenerationLog(
            knowledge_record_id=knowledge_record_id,
            generated_content_id=generated_content_id,
            job_type=job_type,
            idempotency_key=idempotency_key,
            status=GenerationStatus.PENDING.value,
            progress_percent=0,
        )
        self._session.add(log)
        self._session.flush()
        self._session.refresh(log)
        return log

    def update_log_sync(self, log: GenerationLog) -> None:
        self._session.flush()
        self._session.refresh(log)

    def replace_versions_sync(
        self,
        record: GeneratedContent,
        versions: list[VersionResult],
    ) -> GeneratedContent:
        self._session.execute(
            delete(ContentVersion).where(ContentVersion.generated_content_id == record.id)
        )
        for version in versions:
            self._session.add(
                ContentVersion(
                    generated_content_id=record.id,
                    version=version.version,
                    title=version.title,
                    content=version.content,
                    metadata_json=json.dumps(version.metadata) if version.metadata else None,
                )
            )
        record.status = GenerationStatus.COMPLETED.value
        record.progress_percent = 100
        record.error_message = None
        self._session.flush()
        self._session.refresh(record)
        return record
