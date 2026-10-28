"""Brand profiles API router."""
from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, status

from app.api.deps import get_brand_service, get_current_user
from app.models.user import User
from app.schemas.brand import BrandProfileResponse, BrandProfileUpdate
from app.services.brand_service import BrandService

router = APIRouter(prefix="/brands", tags=["brands"])


@router.get(
    "/me",
    response_model=BrandProfileResponse,
    status_code=status.HTTP_200_OK,
    summary="Get active brand profile for current user",
)
async def get_my_brand(
    current_user: Annotated[User, Depends(get_current_user)],
    brand_service: Annotated[BrandService, Depends(get_brand_service)],
) -> BrandProfileResponse:
    return await brand_service.get_or_create_default(current_user.id)


@router.put(
    "/me",
    response_model=BrandProfileResponse,
    status_code=status.HTTP_200_OK,
    summary="Update active brand profile",
)
async def update_my_brand(
    payload: BrandProfileUpdate,
    current_user: Annotated[User, Depends(get_current_user)],
    brand_service: Annotated[BrandService, Depends(get_brand_service)],
) -> BrandProfileResponse:
    return await brand_service.update_brand(current_user.id, payload)
