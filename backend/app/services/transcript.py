"""Transcript service."""
from __future__ import annotations

import uuid

from app.core.errors import NotFoundError
from app.models.transcript import Transcript
from app.repositories.transcript import TranscriptRepository
from app.schemas.transcript import TranscriptListResponse, TranscriptResponse


class TranscriptService:
    def __init__(self, transcript_repo: TranscriptRepository) -> None:
        self._transcripts = transcript_repo

    async def get_transcript(
        self, owner_id: uuid.UUID, transcript_id: uuid.UUID
    ) -> TranscriptResponse:
        transcript = await self._transcripts.get_by_id_for_owner(transcript_id, owner_id)
        if transcript is None:
            raise NotFoundError("transcript not found")
        return self._to_response(transcript)

    async def list_for_project(
        self, owner_id: uuid.UUID, project_id: uuid.UUID
    ) -> TranscriptListResponse:
        items = await self._transcripts.list_for_project(project_id, owner_id)
        return TranscriptListResponse(
            items=[self._to_response(t) for t in items],
            total=len(items),
        )

    async def list_for_asset(
        self, owner_id: uuid.UUID, asset_id: uuid.UUID
    ) -> TranscriptListResponse:
        items = await self._transcripts.list_for_asset(asset_id, owner_id)
        return TranscriptListResponse(
            items=[self._to_response(t) for t in items],
            total=len(items),
        )

    async def delete_transcript(
        self, owner_id: uuid.UUID, transcript_id: uuid.UUID
    ) -> None:
        transcript = await self._transcripts.get_by_id_for_owner(transcript_id, owner_id)
        if transcript is None:
            raise NotFoundError("transcript not found")
        await self._transcripts.delete(transcript)

    @staticmethod
    def _to_response(transcript: Transcript) -> TranscriptResponse:
        return TranscriptResponse(
            id=transcript.id,
            asset_id=transcript.asset_id,
            project_id=transcript.project_id,
            language=transcript.language,
            content=transcript.content,
            word_count=transcript.word_count,
            duration=transcript.duration,
            confidence_score=transcript.confidence_score,
            status=transcript.status,
            progress_percent=transcript.progress_percent,
            error_message=transcript.error_message,
            created_at=transcript.created_at,
            updated_at=transcript.updated_at,
        )
