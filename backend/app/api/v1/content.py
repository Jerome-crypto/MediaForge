"""Generated content API routes."""
from __future__ import annotations

import uuid
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query, status
from fastapi.responses import Response

from app.api.deps import (
    get_current_user,
    get_generated_content_service,
    get_translation_service,
)
from app.models.user import User
from app.schemas.generated_content import (
    GenerateContentRequest,
    GenerateContentResponse,
    GeneratedContentListResponse,
    GeneratedContentResponse,
    RegenerateContentRequest,
)
from app.schemas.translation import (
    TranslateContentRequest,
    TranslateTextRequest,
    TranslationResponse,
)
from app.services.generated_content import GeneratedContentService
from app.services.translation_service import TranslationService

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


@router.post(
    "/{content_id}/translate",
    response_model=TranslationResponse,
    status_code=status.HTTP_200_OK,
    summary="Translate generated content into target language",
)
async def translate_content(
    content_id: uuid.UUID,
    payload: TranslateContentRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    translation_service: Annotated[TranslationService, Depends(get_translation_service)],
) -> TranslationResponse:
    """Translates existing content using Groq Llama 3.3 70B multilingual prompt."""
    return await translation_service.translate_generated_content(
        current_user.id, content_id, payload
    )


@router.post(
    "/translate-text",
    response_model=TranslationResponse,
    status_code=status.HTTP_200_OK,
    summary="Translate raw text into target language",
)
async def translate_raw_text(
    payload: TranslateTextRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    translation_service: Annotated[TranslationService, Depends(get_translation_service)],
) -> TranslationResponse:
    """Translates arbitrary text snippet into target language."""
    return await translation_service.translate_text(payload)
