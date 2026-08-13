"""Voice library API routes."""
from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, Response, UploadFile, status

from app.api.deps import get_current_user, get_narration_service
from app.models.user import User
from app.schemas.voice import (
    CreateCustomVoiceRequest,
    VoiceListResponse,
    VoicePreviewResponse,
    VoiceResponse,
)
from app.services.narration import NarrationService

router = APIRouter(prefix="/voices", tags=["voices"])


@router.get("", response_model=VoiceListResponse)
async def list_voices(
    _current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[NarrationService, Depends(get_narration_service)],
) -> VoiceListResponse:
    return await service.list_voices()


@router.post("/custom", response_model=VoiceResponse, status_code=status.HTTP_201_CREATED)
async def create_custom_voice(
    payload: CreateCustomVoiceRequest,
    _current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[NarrationService, Depends(get_narration_service)],
) -> VoiceResponse:
    return await service.create_custom_voice(
        name=payload.name,
        language=payload.language,
        gender=payload.gender,
        description=payload.description,
        engine=payload.engine,
    )


@router.post("/clone", response_model=VoiceResponse, status_code=status.HTTP_201_CREATED)
async def clone_voice(
    file: Annotated[UploadFile, File(...)],
    name: Annotated[str, Form(...)],
    language: Annotated[str, Form()] = "English",
    gender: Annotated[str, Form()] = "Male",
    description: Annotated[str, Form()] = "Cloned custom voice sample",
    _current_user: Annotated[User, Depends(get_current_user)] = None,
    service: Annotated[NarrationService, Depends(get_narration_service)] = None,
) -> VoiceResponse:
    content = await file.read()
    filename = file.filename or "sample.wav"
    return await service.clone_voice(
        name=name,
        file_bytes=content,
        filename=filename,
        language=language,
        gender=gender,
        description=description,
    )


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


@router.get("/{voice_id}/audio-preview")
async def stream_voice_audio_preview(
    voice_id: uuid.UUID,
    service: Annotated[NarrationService, Depends(get_narration_service)],
) -> Response:
    audio_bytes, media_type = await service.get_voice_preview_audio(voice_id)
    return Response(content=audio_bytes, media_type=media_type)

