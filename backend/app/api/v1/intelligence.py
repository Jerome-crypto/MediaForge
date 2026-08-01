"""Content intelligence routes."""
from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends

from app.api.deps import get_content_intelligence_service, get_current_user
from app.models.user import User
from app.schemas.content_intelligence import (
    ContentIntelligenceListResponse,
    ContentIntelligenceResponse,
)
from app.services.content_intelligence import ContentIntelligenceService

router = APIRouter(prefix="/intelligence", tags=["content-intelligence"])


@router.get("/project/{project_id}", response_model=ContentIntelligenceListResponse)
async def get_project_intelligence(
    project_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    intelligence_service: Annotated[
        ContentIntelligenceService, Depends(get_content_intelligence_service)
    ],
) -> ContentIntelligenceListResponse:
    return await intelligence_service.get_for_project(current_user.id, project_id)


@router.get("/asset/{asset_id}", response_model=ContentIntelligenceResponse)
async def get_asset_intelligence(
    asset_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    intelligence_service: Annotated[
        ContentIntelligenceService, Depends(get_content_intelligence_service)
    ],
) -> ContentIntelligenceResponse:
    return await intelligence_service.get_for_asset(current_user.id, asset_id)
