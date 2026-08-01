"""Media intelligence API routes."""
from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.api.deps import get_current_user, get_media_intelligence_service
from app.models.user import User
from app.schemas.media_intelligence import (
    MediaHighlightListResponse,
    MediaOCRListResponse,
    MediaSceneListResponse,
    MediaSearchResponse,
    MediaTimelineResponse,
)
from app.services.media_intelligence import MediaIntelligenceService

router = APIRouter(prefix="/media", tags=["media"])


@router.get("/{asset_id}/timeline", response_model=MediaTimelineResponse)
async def get_media_timeline(
    asset_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[MediaIntelligenceService, Depends(get_media_intelligence_service)],
) -> MediaTimelineResponse:
    return await service.get_timeline(current_user.id, asset_id)


@router.get("/{asset_id}/scenes", response_model=MediaSceneListResponse)
async def get_media_scenes(
    asset_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[MediaIntelligenceService, Depends(get_media_intelligence_service)],
) -> MediaSceneListResponse:
    return await service.get_scenes(current_user.id, asset_id)


@router.get("/{asset_id}/highlights", response_model=MediaHighlightListResponse)
async def get_media_highlights(
    asset_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[MediaIntelligenceService, Depends(get_media_intelligence_service)],
) -> MediaHighlightListResponse:
    return await service.get_highlights(current_user.id, asset_id)


@router.get("/{asset_id}/ocr", response_model=MediaOCRListResponse)
async def get_media_ocr(
    asset_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[MediaIntelligenceService, Depends(get_media_intelligence_service)],
) -> MediaOCRListResponse:
    return await service.get_ocr(current_user.id, asset_id)


@router.get("/{asset_id}/search", response_model=MediaSearchResponse)
async def search_media(
    asset_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[MediaIntelligenceService, Depends(get_media_intelligence_service)],
    q: Annotated[str, Query(min_length=1)],
) -> MediaSearchResponse:
    return await service.search(current_user.id, asset_id, q)
