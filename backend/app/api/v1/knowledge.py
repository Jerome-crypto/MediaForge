"""Knowledge API routes."""
from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, status

from app.api.deps import get_current_user, get_knowledge_service
from app.models.user import User
from app.schemas.knowledge import (
    KnowledgeListResponse,
    KnowledgeRecordResponse,
    RegenerateRequest,
)
from app.services.knowledge import KnowledgeService

router = APIRouter(prefix="/knowledge", tags=["knowledge"])


@router.get("/project/{project_id}", response_model=KnowledgeListResponse)
async def list_project_knowledge(
    project_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    knowledge_service: Annotated[KnowledgeService, Depends(get_knowledge_service)],
) -> KnowledgeListResponse:
    return await knowledge_service.list_for_project(current_user.id, project_id)


@router.get("/asset/{asset_id}", response_model=KnowledgeRecordResponse)
async def get_asset_knowledge(
    asset_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    knowledge_service: Annotated[KnowledgeService, Depends(get_knowledge_service)],
) -> KnowledgeRecordResponse:
    return await knowledge_service.get_for_asset(current_user.id, asset_id)


@router.get("/{knowledge_id}", response_model=KnowledgeRecordResponse)
async def get_knowledge(
    knowledge_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    knowledge_service: Annotated[KnowledgeService, Depends(get_knowledge_service)],
) -> KnowledgeRecordResponse:
    return await knowledge_service.get_by_id(current_user.id, knowledge_id)


@router.post(
    "/{knowledge_id}/regenerate",
    response_model=KnowledgeRecordResponse,
    status_code=status.HTTP_200_OK,
)
async def regenerate_knowledge(
    knowledge_id: uuid.UUID,
    payload: RegenerateRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    knowledge_service: Annotated[KnowledgeService, Depends(get_knowledge_service)],
) -> KnowledgeRecordResponse:
    return await knowledge_service.regenerate(
        current_user.id, knowledge_id, payload.components
    )
