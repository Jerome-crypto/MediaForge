"""Podcast API routes."""
from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, status

from app.api.deps import get_current_user, get_podcast_service
from app.models.user import User
from app.schemas.podcast import (
    GeneratePodcastRequest,
    GeneratePodcastResponse,
    PodcastListResponse,
    PodcastResponse,
    RegeneratePodcastRequest,
)
from app.services.podcast import PodcastService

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
