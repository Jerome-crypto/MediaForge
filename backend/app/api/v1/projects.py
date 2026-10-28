"""Project routes."""
from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query, status

from app.api.deps import (
    get_current_user,
    get_generated_content_service,
    get_project_service,
    get_thumbnail_service,
)
from app.models.project import ProjectStatus
from app.models.user import User
from app.schemas.project import (
    ProjectCreate,
    ProjectListResponse,
    ProjectResponse,
    ProjectUpdate,
)
from app.schemas.thumbnail import GenerateThumbnailRequest, ThumbnailResponse
from app.services.generated_content import GeneratedContentService
from app.services.project import ProjectService
from app.services.thumbnail_service import ThumbnailService

router = APIRouter(prefix="/projects", tags=["projects"])


@router.post("", response_model=ProjectResponse, status_code=status.HTTP_201_CREATED)
async def create_project(
    payload: ProjectCreate,
    current_user: Annotated[User, Depends(get_current_user)],
    project_service: Annotated[ProjectService, Depends(get_project_service)],
) -> ProjectResponse:
    return await project_service.create_project(current_user.id, payload)


@router.get("", response_model=ProjectListResponse)
async def list_projects(
    current_user: Annotated[User, Depends(get_current_user)],
    project_service: Annotated[ProjectService, Depends(get_project_service)],
    status_filter: Annotated[ProjectStatus | None, Query(alias="status")] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> ProjectListResponse:
    return await project_service.list_projects(
        current_user.id, status=status_filter, limit=limit, offset=offset
    )


@router.get("/{project_id}", response_model=ProjectResponse)
async def get_project(
    project_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    project_service: Annotated[ProjectService, Depends(get_project_service)],
) -> ProjectResponse:
    return await project_service.get_project(current_user.id, project_id)


@router.patch("/{project_id}", response_model=ProjectResponse)
async def update_project(
    project_id: uuid.UUID,
    payload: ProjectUpdate,
    current_user: Annotated[User, Depends(get_current_user)],
    project_service: Annotated[ProjectService, Depends(get_project_service)],
) -> ProjectResponse:
    return await project_service.update_project(current_user.id, project_id, payload)


@router.delete("/{project_id}", response_model=ProjectResponse)
async def archive_project(
    project_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    project_service: Annotated[ProjectService, Depends(get_project_service)],
) -> ProjectResponse:
    return await project_service.archive_project(current_user.id, project_id)


@router.post("/{project_id}/generate", status_code=status.HTTP_202_ACCEPTED)
async def generate_project_content(
    project_id: uuid.UUID,
    payload: dict,
    current_user: Annotated[User, Depends(get_current_user)],
    content_service: Annotated[GeneratedContentService, Depends(get_generated_content_service)],
) -> dict:
    """Direct AI generation for a project using unified GeneratedContentService."""
    content_type = payload.get("content_type", "social")
    prompt_override = payload.get("prompt", "") or ""
    tone = payload.get("tone", "professional")

    saved = await content_service.generate_from_project_context(
        owner_id=current_user.id,
        project_id=project_id,
        content_type=content_type,
        tone=tone,
        prompt_override=prompt_override,
    )

    result_text = ""
    if saved.versions:
        result_text = saved.versions[0].content

    return {
        "id": str(saved.id),
        "project_id": str(project_id),
        "content_type": content_type,
        "content": result_text,
        "status": "completed",
        "word_count": len(result_text.split()),
    }


@router.post(
    "/{project_id}/generate-thumbnail",
    response_model=ThumbnailResponse,
    status_code=status.HTTP_200_OK,
    summary="Generate high-impact video/social thumbnail",
)
async def generate_project_thumbnail(
    project_id: uuid.UUID,
    payload: GenerateThumbnailRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    thumbnail_service: Annotated[ThumbnailService, Depends(get_thumbnail_service)],
) -> ThumbnailResponse:
    """Extracts video keyframes and composes a bold, high-contrast thumbnail graphic."""
    if payload.project_id != project_id:
        payload = payload.model_copy(update={"project_id": project_id})
    return await thumbnail_service.generate_thumbnail(current_user.id, payload)


