"""Podcast API routes."""
from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, status

from app.api.deps import get_current_user, get_podcast_audio_service, get_podcast_service
from app.models.user import User
from app.schemas.podcast import (
    GeneratePodcastAudioRequest,
    GeneratePodcastRequest,
    GeneratePodcastResponse,
    PodcastAudioResponse,
    PodcastListResponse,
    PodcastResponse,
    RegeneratePodcastRequest,
)
from app.services.podcast import PodcastService
from app.services.podcast_audio_service import PodcastAudioService

router = APIRouter(prefix="/podcasts", tags=["podcasts"])


@router.post("/generate", response_model=GeneratePodcastResponse, status_code=status.HTTP_202_ACCEPTED)
async def generate_podcast(
    payload: GeneratePodcastRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[PodcastService, Depends(get_podcast_service)],
) -> GeneratePodcastResponse:
    return await service.generate(current_user.id, payload)


@router.get("/project/{project_id}", response_model=PodcastListResponse)
async def list_project_podcasts(
    project_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[PodcastService, Depends(get_podcast_service)],
) -> PodcastListResponse:
    return await service.list_for_project(current_user.id, project_id)


@router.get("/{podcast_id}", response_model=PodcastResponse)
async def get_podcast(
    podcast_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[PodcastService, Depends(get_podcast_service)],
) -> PodcastResponse:
    return await service.get_by_id(current_user.id, podcast_id)


@router.post("/regenerate", response_model=PodcastResponse, status_code=status.HTTP_200_OK)
async def regenerate_podcast(
    payload: RegeneratePodcastRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[PodcastService, Depends(get_podcast_service)],
) -> PodcastResponse:
    return await service.regenerate(current_user.id, payload)


@router.delete("/{podcast_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_podcast(
    podcast_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[PodcastService, Depends(get_podcast_service)],
) -> None:
    await service.delete(current_user.id, podcast_id)


@router.post(
    "/{podcast_id}/synthesize-audio",
    response_model=PodcastAudioResponse,
    status_code=status.HTTP_200_OK,
    summary="Synthesize podcast script into multi-voice audio",
)
async def synthesize_podcast_audio(
    podcast_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    audio_service: Annotated[PodcastAudioService, Depends(get_podcast_audio_service)],
    payload: GeneratePodcastAudioRequest | None = None,
) -> PodcastAudioResponse:
    """Convert a podcast's script into a real multi-voice audio MP3 episode.

    Uses Edge-TTS neural voices (one per speaker/host) and FFmpeg to stitch
    segments with natural conversational pauses.
    """
    voice_overrides = payload.voice_overrides if payload else None

    result = await audio_service.generate_audio(
        owner_id=current_user.id,
        podcast_id=podcast_id,
        voice_overrides=voice_overrides,
    )

    return PodcastAudioResponse(
        podcast_id=podcast_id,
        storage_path=result.storage_path,
        download_url=result.download_url,
        duration_seconds=result.duration_seconds,
        file_size=result.file_size,
        format=result.format,
        segments_rendered=result.segments_rendered,
    )

