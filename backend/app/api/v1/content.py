"""Generated content API routes."""
from __future__ import annotations

import uuid
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query, status
from fastapi.responses import Response

from app.api.deps import get_current_user, get_generated_content_service
from app.models.user import User
from app.schemas.generated_content import (
    GenerateContentRequest,
    GenerateContentResponse,
    GeneratedContentListResponse,
    GeneratedContentResponse,
    RegenerateContentRequest,
)
from app.services.generated_content import GeneratedContentService

router = APIRouter(prefix="/content", tags=["content"])


@router.post(
    "/generate",
    response_model=GenerateContentResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
async def generate_content(
    payload: GenerateContentRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[GeneratedContentService, Depends(get_generated_content_service)],
) -> GenerateContentResponse:
    result = await service.generate(current_user.id, payload)
    return result


@router.get("/project/{project_id}", response_model=GeneratedContentListResponse)
async def list_project_content(
    project_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[GeneratedContentService, Depends(get_generated_content_service)],
) -> GeneratedContentListResponse:
    return await service.list_for_project(current_user.id, project_id)


@router.get("/{content_id}", response_model=GeneratedContentResponse)
async def get_content(
    content_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[GeneratedContentService, Depends(get_generated_content_service)],
) -> GeneratedContentResponse:
    return await service.get_by_id(current_user.id, content_id)


@router.post(
    "/regenerate",
    response_model=GeneratedContentResponse,
    status_code=status.HTTP_200_OK,
)
async def regenerate_content(
    payload: RegenerateContentRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[GeneratedContentService, Depends(get_generated_content_service)],
) -> GeneratedContentResponse:
    return await service.regenerate(current_user.id, payload.content_id, payload)


@router.delete("/{content_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_content(
    content_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[GeneratedContentService, Depends(get_generated_content_service)],
) -> None:
    await service.delete(current_user.id, content_id)


@router.get("/{content_id}/export")
async def export_content(
    content_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[GeneratedContentService, Depends(get_generated_content_service)],
    export_format: Literal["txt", "markdown", "docx"] = Query("txt", alias="format"),
) -> Response:
    data, media_type, extension = await service.export(
        current_user.id, content_id, export_format
    )
    return Response(
        content=data,
        media_type=media_type,
        headers={
            "Content-Disposition": f'attachment; filename="content-{content_id}.{extension}"'
        },
    )
