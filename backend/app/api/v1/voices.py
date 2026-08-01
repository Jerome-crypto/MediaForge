"""Voice library API routes."""
from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, status

from app.api.deps import get_current_user, get_narration_service
from app.models.user import User
from app.schemas.voice import VoiceListResponse, VoicePreviewResponse, VoiceResponse
from app.services.narration import NarrationService

router = APIRouter(prefix="/voices", tags=["voices"])


@router.get("", response_model=VoiceListResponse)
async def list_voices(
    _current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[NarrationService, Depends(get_narration_service)],
) -> VoiceListResponse:
    return await service.list_voices()


@router.get("/{voice_id}", response_model=VoiceResponse)
async def get_voice(
    voice_id: uuid.UUID,
    _current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[NarrationService, Depends(get_narration_service)],
) -> VoiceResponse:
    return await service.get_voice(voice_id)


@router.post("/{voice_id}/preview", response_model=VoicePreviewResponse, status_code=status.HTTP_200_OK)
async def preview_voice(
    voice_id: uuid.UUID,
    _current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[NarrationService, Depends(get_narration_service)],
) -> VoicePreviewResponse:
    return await service.preview_voice(voice_id)
