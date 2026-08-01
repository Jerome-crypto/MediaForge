"""Storytelling API routes."""
from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, status

from app.api.deps import get_current_user, get_story_service
from app.models.user import User
from app.schemas.story import (
    GenerateStoryRequest,
    GenerateStoryResponse,
    RegenerateStoryRequest,
    StoryListResponse,
    StoryResponse,
)
from app.services.story import StoryService

router = APIRouter(prefix="/stories", tags=["stories"])


@router.post("/generate", response_model=GenerateStoryResponse, status_code=status.HTTP_202_ACCEPTED)
async def generate_story(
    payload: GenerateStoryRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[StoryService, Depends(get_story_service)],
) -> GenerateStoryResponse:
    return await service.generate(current_user.id, payload)


@router.get("/{story_id}", response_model=StoryResponse)
async def get_story(
    story_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[StoryService, Depends(get_story_service)],
) -> StoryResponse:
    return await service.get_by_id(current_user.id, story_id)


@router.get("/project/{project_id}", response_model=StoryListResponse)
async def list_project_stories(
    project_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[StoryService, Depends(get_story_service)],
) -> StoryListResponse:
    return await service.list_for_project(current_user.id, project_id)


@router.post("/regenerate", response_model=StoryResponse, status_code=status.HTTP_200_OK)
async def regenerate_story(
    payload: RegenerateStoryRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[StoryService, Depends(get_story_service)],
) -> StoryResponse:
    return await service.regenerate(current_user.id, payload)


@router.delete("/{story_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_story(
    story_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[StoryService, Depends(get_story_service)],
) -> None:
    await service.delete(current_user.id, story_id)
