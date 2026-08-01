"""Transcript routes."""
from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, status

from app.api.deps import get_current_user, get_transcript_service
from app.models.user import User
from app.schemas.transcript import TranscriptListResponse, TranscriptResponse
from app.services.transcript import TranscriptService

router = APIRouter(prefix="/transcripts", tags=["transcripts"])


@router.get("/project/{project_id}", response_model=TranscriptListResponse)
async def list_project_transcripts(
    project_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    transcript_service: Annotated[TranscriptService, Depends(get_transcript_service)],
) -> TranscriptListResponse:
    return await transcript_service.list_for_project(current_user.id, project_id)


@router.get("/asset/{asset_id}", response_model=TranscriptListResponse)
async def list_asset_transcripts(
    asset_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    transcript_service: Annotated[TranscriptService, Depends(get_transcript_service)],
) -> TranscriptListResponse:
    return await transcript_service.list_for_asset(current_user.id, asset_id)


@router.get("/{transcript_id}", response_model=TranscriptResponse)
async def get_transcript(
    transcript_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    transcript_service: Annotated[TranscriptService, Depends(get_transcript_service)],
) -> TranscriptResponse:
    return await transcript_service.get_transcript(current_user.id, transcript_id)


@router.delete("/{transcript_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_transcript(
    transcript_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    transcript_service: Annotated[TranscriptService, Depends(get_transcript_service)],
) -> None:
    await transcript_service.delete_transcript(current_user.id, transcript_id)
