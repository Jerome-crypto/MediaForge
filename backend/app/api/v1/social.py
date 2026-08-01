"""Social media accounts and direct publishing routes."""
from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, status

from app.api.deps import get_current_user, get_social_service
from app.models.user import User
from app.schemas.social import (
    ConnectAccountRequest,
    PublishPostRequest,
    PublishPostResponse,
    SocialAccountListResponse,
    SocialAccountResponse,
    SocialPublicationResponse,
)
from app.services.social import SocialService

router = APIRouter(prefix="/social", tags=["social"])


@router.get("/accounts", response_model=SocialAccountListResponse)
async def list_social_accounts(
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[SocialService, Depends(get_social_service)],
) -> SocialAccountListResponse:
    return await service.list_accounts(current_user.id)


@router.post("/connect", response_model=SocialAccountResponse, status_code=status.HTTP_201_CREATED)
async def connect_social_account(
    payload: ConnectAccountRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[SocialService, Depends(get_social_service)],
) -> SocialAccountResponse:
    return await service.connect_account(current_user.id, payload)


@router.delete("/accounts/{account_id}", status_code=status.HTTP_204_NO_CONTENT)
async def disconnect_social_account(
    account_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[SocialService, Depends(get_social_service)],
) -> None:
    await service.disconnect_account(current_user.id, account_id)


@router.post("/publish", response_model=PublishPostResponse, status_code=status.HTTP_200_OK)
async def publish_post(
    payload: PublishPostRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[SocialService, Depends(get_social_service)],
) -> PublishPostResponse:
    return await service.publish_post(current_user.id, payload)


@router.get("/publications/project/{project_id}", response_model=list[SocialPublicationResponse])
async def list_project_publications(
    project_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[SocialService, Depends(get_social_service)],
) -> list[SocialPublicationResponse]:
    return await service.list_project_publications(current_user.id, project_id)
