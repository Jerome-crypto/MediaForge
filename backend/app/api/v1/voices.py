"""Voice library API routes."""
from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, HTTPException, Response, UploadFile, status
from pydantic import BaseModel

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

_MAX_UPLOAD_MB = 25


@router.get("", response_model=VoiceListResponse)
async def list_voices(
    _current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[NarrationService, Depends(get_narration_service)],
) -> VoiceListResponse:
    return await service.list_voices()


@router.get("/capabilities")
async def get_voice_capabilities(
    _current_user: Annotated[User, Depends(get_current_user)],
) -> dict:
    """Return which cloning engines are available on this deployment."""
    from app.ai.voice.providers.chatterbox import ChatterboxProvider
    from app.core.config import get_settings
    settings = get_settings()
    chatterbox_ok = ChatterboxProvider.is_available()
    elevenlabs_ok = bool(settings.elevenlabs_api_key)
    return {
        "cloning_available": chatterbox_ok or elevenlabs_ok,
        "cloning_provider": (
            "chatterbox" if chatterbox_ok
            else "elevenlabs" if elevenlabs_ok
            else None
        ),
        "cloning_is_free": chatterbox_ok,
    }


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
    # NOTE: No default values — FastAPI enforces these dependencies strictly.
    _current_user: Annotated[User, Depends(get_current_user)] = ...,  # type: ignore[assignment]
    service: Annotated[NarrationService, Depends(get_narration_service)] = ...,  # type: ignore[assignment]
) -> VoiceResponse:
    content = await file.read()

    # Validate file size
    if len(content) > _MAX_UPLOAD_MB * 1024 * 1024:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"Voice sample exceeds the {_MAX_UPLOAD_MB}MB limit.",
        )

    # Validate MIME type (browsers may lie, but this catches obvious mistakes)
    allowed_types = {
        "audio/wav", "audio/x-wav", "audio/wave",
        "audio/mpeg", "audio/mp3",
        "audio/mp4", "audio/x-m4a",
        "audio/webm", "audio/ogg",
    }
    if file.content_type and file.content_type not in allowed_types:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail=f"Unsupported audio format: {file.content_type}. Accepted: wav, mp3, m4a, webm, ogg.",
        )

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


@router.delete("/{voice_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_voice(
    voice_id: uuid.UUID,
    _current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[NarrationService, Depends(get_narration_service)],
) -> None:
    """Permanently delete a custom voice and its stored audio sample."""
    from app.core.errors import NotFoundError
    try:
        await service.delete_voice(voice_id)
    except NotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


class NarrateTextRequest(BaseModel):
    text: str

    model_config = {"json_schema_extra": {"example": {"text": "Hello, this is a quick narration test."}}}


class NarrateTextResponse(BaseModel):
    download_url: str | None = None
    content_type: str


@router.post("/{voice_id}/narrate-text", status_code=status.HTTP_200_OK)
async def narrate_text_quick(
    voice_id: uuid.UUID,
    payload: NarrateTextRequest,
    _current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[NarrationService, Depends(get_narration_service)],
) -> Response:
    """Instantly synthesize arbitrary text with the given voice.

    Returns raw audio bytes (WAV or MP3) directly — no Narration record created.
    Perfect for in-app voice previews and quick tests.
    """
    from app.core.errors import NotFoundError, ValidationError as MFValidationError
    try:
        audio_bytes, media_type = await service.narrate_text_quick(voice_id, payload.text)
        return Response(content=audio_bytes, media_type=media_type)
    except NotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except MFValidationError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc

