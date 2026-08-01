"""Narration API routes."""
from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, status

from app.api.deps import get_current_user, get_narration_service
from app.models.user import User
from app.schemas.voice import (
    GenerateNarrationRequest,
    GenerateNarrationResponse,
    NarrationListResponse,
    NarrationResponse,
)
from app.services.narration import NarrationService

router = APIRouter(prefix="/narration", tags=["narration"])


@router.post("/generate", response_model=GenerateNarrationResponse, status_code=status.HTTP_202_ACCEPTED)
async def generate_narration(
    payload: GenerateNarrationRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[NarrationService, Depends(get_narration_service)],
) -> GenerateNarrationResponse:
    return await service.generate(current_user.id, payload)


@router.get("/project/{project_id}", response_model=NarrationListResponse)
async def list_project_narrations(
    project_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[NarrationService, Depends(get_narration_service)],
) -> NarrationListResponse:
    return await service.list_for_project(current_user.id, project_id)


@router.get("/{narration_id}", response_model=NarrationResponse)
async def get_narration(
    narration_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[NarrationService, Depends(get_narration_service)],
) -> NarrationResponse:
    return await service.get_by_id(current_user.id, narration_id)


@router.delete("/{narration_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_narration(
    narration_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[NarrationService, Depends(get_narration_service)],
) -> None:
    await service.delete(current_user.id, narration_id)
