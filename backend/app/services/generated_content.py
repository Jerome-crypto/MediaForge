"""Content studio application service."""
from __future__ import annotations

import json
import uuid

from app.ai.content_studio.engine import ContentGenerationEngine
from app.ai.content_studio.exports.service import ContentExportService, ExportFormat
from app.ai.content_studio.schemas import VersionResult
from app.core.errors import NotFoundError, ValidationError
from app.models.generated_content import ContentTone, GeneratedContent, GenerationStatus, StudioContentType
from app.models.knowledge import KnowledgeStatus
from app.repositories.generated_content import GeneratedContentRepository
from app.repositories.knowledge import KnowledgeRepository
from app.repositories.transcript import TranscriptRepository
from app.schemas.generated_content import (
    ContentVersionResponse,
    GenerateContentRequest,
    GenerateContentResponse,
    GeneratedContentListResponse,
    GeneratedContentResponse,
    RegenerateContentRequest,
)


class GeneratedContentService:
    def __init__(
        self,
        content_repo: GeneratedContentRepository,
        knowledge_repo: KnowledgeRepository,
        transcript_repo: TranscriptRepository,
        engine: ContentGenerationEngine | None = None,
        exporter: ContentExportService | None = None,
    ) -> None:
        self._content = content_repo
        self._knowledge = knowledge_repo
        self._transcripts = transcript_repo
        self._engine = engine or ContentGenerationEngine()
        self._exporter = exporter or ContentExportService()

    async def generate(
        self,
        owner_id: uuid.UUID,
        payload: GenerateContentRequest,
    ) -> GenerateContentResponse:
        record = await self._knowledge.get_by_id_for_owner(
            payload.knowledge_record_id, owner_id
        )
        if record is None:
            raise NotFoundError("knowledge record not found")
        if record.status != KnowledgeStatus.COMPLETED.value:
            raise ValidationError("knowledge record is not ready for content generation")

        self._validate_content_types(payload.content_types)
        self._validate_tone(payload.tone)

        if payload.background and len(payload.content_types) > 0:
            from app.workers.jobs.content import enqueue_batch_generation

            items = []
            for content_type in payload.content_types:
                pending = await self._content.create_pending(
                    project_id=record.project_id,
                    knowledge_record_id=record.id,
                    content_type=content_type,
                    tone=payload.tone,
                )
                items.append(self._to_response(pending))

            enqueue_batch_generation(
                str(record.id),
                payload.content_types,
                payload.tone,
                [str(item.id) for item in items],
            )
            return GenerateContentResponse(items=items, enqueued=True)

        results = []
        transcript = await self._get_transcript_content(owner_id, record.transcript_id)
        for content_type in payload.content_types:
            gen_result = self._engine.generate(
                record, content_type, payload.tone, transcript=transcript
            )
            saved = await self._content.create_pending(
                project_id=record.project_id,
                knowledge_record_id=record.id,
                content_type=content_type,
                tone=payload.tone,
            )
            saved = await self._content.save_generation(saved, gen_result)
            loaded = await self._content.get_by_id_for_owner(saved.id, owner_id)
            if loaded is None:
                raise NotFoundError("generated content not found after save")
            results.append(self._to_response(loaded))
        return GenerateContentResponse(items=results, enqueued=False)

    async def get_by_id(
        self, owner_id: uuid.UUID, content_id: uuid.UUID
    ) -> GeneratedContentResponse:
        record = await self._content.get_by_id_for_owner(content_id, owner_id)
        if record is None:
            raise NotFoundError("generated content not found")
        return self._to_response(record)

    async def list_for_project(
        self, owner_id: uuid.UUID, project_id: uuid.UUID
    ) -> GeneratedContentListResponse:
        items = await self._content.list_for_project(project_id, owner_id)
        return GeneratedContentListResponse(
            items=[self._to_response(r) for r in items],
            total=len(items),
        )

    async def regenerate(
        self,
        owner_id: uuid.UUID,
        content_id: uuid.UUID,
        payload: RegenerateContentRequest,
    ) -> GeneratedContentResponse:
        record = await self._content.get_by_id_for_owner(content_id, owner_id)
        if record is None:
            raise NotFoundError("generated content not found")

        knowledge = await self._knowledge.get_by_id_for_owner(
            record.knowledge_record_id, owner_id
        )
        if knowledge is None:
            raise NotFoundError("knowledge record not found")

        tone = payload.tone or record.tone
        self._validate_tone(tone)

        transcript = await self._get_transcript_content(owner_id, knowledge.transcript_id)
        gen_result = self._engine.generate(
            knowledge, record.content_type, tone, transcript=transcript
        )

        if payload.versions:
            allowed = {v.lower() for v in payload.versions}
            gen_result.versions = [v for v in gen_result.versions if v.version in allowed]
            if not gen_result.versions:
                raise ValidationError("no versions generated for requested labels")

        record.tone = tone
        record.status = GenerationStatus.PROCESSING.value
        await self._content.update(record)
        saved = await self._content.save_generation(record, gen_result)
        loaded = await self._content.get_by_id_for_owner(saved.id, owner_id)
        if loaded is None:
            raise NotFoundError("generated content not found after save")
        return self._to_response(loaded)

    async def delete(self, owner_id: uuid.UUID, content_id: uuid.UUID) -> None:
        record = await self._content.get_by_id_for_owner(content_id, owner_id)
        if record is None:
            raise NotFoundError("generated content not found")
        await self._content.delete(record)

    async def export(
        self,
        owner_id: uuid.UUID,
        content_id: uuid.UUID,
        export_format: ExportFormat,
    ) -> tuple[bytes, str, str]:
        record = await self._content.get_by_id_for_owner(content_id, owner_id)
        if record is None:
            raise NotFoundError("generated content not found")
        if record.status != GenerationStatus.COMPLETED.value:
            raise ValidationError("content is not ready for export")
        return self._exporter.export(record, export_format=export_format)

    async def _get_transcript_content(
        self, owner_id: uuid.UUID, transcript_id: uuid.UUID
    ) -> str | None:
        transcript = await self._transcripts.get_by_id_for_owner(transcript_id, owner_id)
        return transcript.content if transcript else None

    @staticmethod
    def _validate_content_types(content_types: list[str]) -> None:
        valid = {t.value for t in StudioContentType}
        invalid = set(content_types) - valid
        if invalid:
            raise ValidationError(f"invalid content_types: {sorted(invalid)}")

    @staticmethod
    def _validate_tone(tone: str) -> None:
        valid = {t.value for t in ContentTone}
        if tone not in valid:
            raise ValidationError(f"invalid tone. allowed: {sorted(valid)}")

    @staticmethod
    def _to_response(record: GeneratedContent) -> GeneratedContentResponse:
        versions = record.__dict__.get("versions") or []
        return GeneratedContentResponse(
            id=record.id,
            project_id=record.project_id,
            knowledge_record_id=record.knowledge_record_id,
            content_type=record.content_type,
            tone=record.tone,
            status=record.status,
            progress_percent=record.progress_percent,
            error_message=record.error_message,
            versions=[
                ContentVersionResponse(
                    id=v.id,
                    version=v.version,
                    title=v.title,
                    content=v.content,
                    metadata_json=v.metadata_json,
                )
                for v in sorted(versions, key=lambda x: x.version)
            ],
        )
