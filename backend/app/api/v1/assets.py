"""Asset routes."""
from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, UploadFile, status

from app.api.deps import get_asset_service, get_current_user
from app.models.user import User
from app.schemas.asset import (
    AssetListResponse,
    AssetResponse,
    ConfirmUploadRequest,
    PresignedUploadRequest,
    PresignedUploadResponse,
)
from app.services.asset import AssetService

router = APIRouter(prefix="/assets", tags=["assets"])


@router.post("/presigned-upload", response_model=PresignedUploadResponse)
async def get_presigned_upload(
    current_user: Annotated[User, Depends(get_current_user)],
    asset_service: Annotated[AssetService, Depends(get_asset_service)],
    req: PresignedUploadRequest,
) -> PresignedUploadResponse:
    """Get a presigned PUT URL to upload media directly to storage without touching API server RAM."""
    return await asset_service.get_presigned_upload(current_user.id, req)


@router.post("/confirm-upload", response_model=AssetResponse, status_code=status.HTTP_201_CREATED)
async def confirm_upload(
    current_user: Annotated[User, Depends(get_current_user)],
    asset_service: Annotated[AssetService, Depends(get_asset_service)],
    req: ConfirmUploadRequest,
) -> AssetResponse:
    """Register an asset once the client has uploaded directly to storage."""
    return await asset_service.confirm_upload(current_user.id, req)


@router.post("/upload", response_model=AssetResponse, status_code=status.HTTP_201_CREATED)
async def upload_asset(
    current_user: Annotated[User, Depends(get_current_user)],
    asset_service: Annotated[AssetService, Depends(get_asset_service)],
    file: Annotated[UploadFile, File()],
    project_id: Annotated[uuid.UUID, Form()],
) -> AssetResponse:
    return await asset_service.upload_asset(current_user.id, project_id, file)


@router.get("/project/{project_id}", response_model=AssetListResponse)
async def list_project_assets(
    project_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    asset_service: Annotated[AssetService, Depends(get_asset_service)],
) -> AssetListResponse:
    return await asset_service.list_project_assets(current_user.id, project_id)


@router.get("/stats")
async def get_storage_stats(
    current_user: Annotated[User, Depends(get_current_user)],
    asset_service: Annotated[AssetService, Depends(get_asset_service)],
) -> dict:
    return await asset_service.get_user_storage_stats(current_user.id)


@router.get("/{asset_id}", response_model=AssetResponse)
async def get_asset(
    asset_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    asset_service: Annotated[AssetService, Depends(get_asset_service)],
) -> AssetResponse:
    return await asset_service.get_asset(current_user.id, asset_id)


@router.delete("/{asset_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_asset(
    asset_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    asset_service: Annotated[AssetService, Depends(get_asset_service)],
) -> None:
    await asset_service.delete_asset(current_user.id, asset_id)
