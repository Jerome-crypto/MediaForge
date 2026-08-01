"""Story video API routes."""
from __future__ import annotations

import subprocess
import tempfile
import uuid
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from app.api.deps import (
    get_asset_repository,
    get_asset_service,
    get_current_user,
    get_video_edit_service,
    get_video_service,
)
from app.models.asset import AssetType
from app.models.user import User
from app.repositories.asset import AssetRepository
from app.schemas.video import (
    GenerateVideoRequest,
    GenerateVideoResponse,
    RegenerateVideoRequest,
    VideoProjectListResponse,
    VideoProjectResponse,
)
from app.schemas.video_edit import (
    PresetListResponse,
    VideoEditJobResponse,
    VideoEditRequest,
)
from app.services.asset import AssetService
from app.services.video import VideoProjectService
from app.services.video_edit_service import VideoEditService

router = APIRouter(prefix="/videos", tags=["videos"])



# ── CRUD ──────────────────────────────────────────────────────────────────────

@router.post("/generate", response_model=GenerateVideoResponse, status_code=status.HTTP_202_ACCEPTED)
async def generate_video(
    payload: GenerateVideoRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[VideoProjectService, Depends(get_video_service)],
) -> GenerateVideoResponse:
    return await service.generate(current_user.id, payload)


@router.get("/project/{project_id}", response_model=VideoProjectListResponse)
async def list_project_videos(
    project_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[VideoProjectService, Depends(get_video_service)],
) -> VideoProjectListResponse:
    return await service.list_for_project(current_user.id, project_id)


@router.post("/regenerate", response_model=VideoProjectResponse, status_code=status.HTTP_200_OK)
async def regenerate_video(
    payload: RegenerateVideoRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[VideoProjectService, Depends(get_video_service)],
) -> VideoProjectResponse:
    return await service.regenerate(current_user.id, payload)


@router.get("/{video_project_id}", response_model=VideoProjectResponse)
async def get_video(
    video_project_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[VideoProjectService, Depends(get_video_service)],
) -> VideoProjectResponse:
    return await service.get_by_id(current_user.id, video_project_id)


@router.delete("/{video_project_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_video(
    video_project_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[VideoProjectService, Depends(get_video_service)],
) -> None:
    await service.delete(current_user.id, video_project_id)


# ── Clip Trim ─────────────────────────────────────────────────────────────────

class ClipTrimRequest(BaseModel):
    asset_id: uuid.UUID
    start_seconds: float = Field(ge=0.0, description="Trim start in seconds")
    end_seconds: float = Field(gt=0.0, description="Trim end in seconds")


class ClipTrimResponse(BaseModel):
    clipped_asset_id: uuid.UUID
    download_url: str
    duration_seconds: float
    file_size: int


@router.post("/clip-trim", response_model=ClipTrimResponse, status_code=status.HTTP_201_CREATED)
async def clip_trim_asset(
    payload: ClipTrimRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    asset_service: Annotated[AssetService, Depends(get_asset_service)],
    asset_repo: Annotated[AssetRepository, Depends(get_asset_repository)],
) -> ClipTrimResponse:
    """Trim a video asset to [start_seconds, end_seconds] and save as a new asset."""
    from app.storage.minio import UPLOADS_BUCKET, get_object, put_object, signed_url

    if payload.end_seconds <= payload.start_seconds:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="end_seconds must be greater than start_seconds",
        )

    # Load original asset — enforces ownership
    original = await asset_service.get_asset(current_user.id, payload.asset_id)

    if original.file_type != "video":
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Only video assets can be trimmed",
        )

    duration = payload.end_seconds - payload.start_seconds
    suffix = Path(original.file_name).suffix or ".mp4"
    storage_key = f"{original.project_id}/{payload.asset_id}/{original.file_name}"

    # Fetch raw bytes from MinIO
    try:
        asset_bytes = get_object(UPLOADS_BUCKET, storage_key)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Could not retrieve asset from storage: {exc}",
        ) from exc

    # Trim with FFmpeg inside a temp dir
    with tempfile.TemporaryDirectory(prefix="mf-clip-") as tmp:
        work = Path(tmp)
        src = work / f"source{suffix}"
        dst = work / f"clip{suffix}"
        src.write_bytes(asset_bytes)

        cmd = [
            "ffmpeg", "-y",
            "-i", str(src),
            "-ss", str(payload.start_seconds),
            "-t", str(duration),
            "-c:v", "libx264",
            "-c:a", "aac",
            "-pix_fmt", "yuv420p",
            str(dst),
        ]
        try:
            subprocess.run(cmd, check=True, capture_output=True)
        except FileNotFoundError as exc:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="ffmpeg is not available on this server",
            ) from exc
        except subprocess.CalledProcessError as exc:
            stderr = (exc.stderr or b"").decode("utf-8", errors="replace")[-400:]
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"ffmpeg trim failed: {stderr}",
            ) from exc

        clip_bytes = dst.read_bytes()

    # Upload the trimmed clip as a new asset in MinIO
    clip_id = uuid.uuid4()
    clip_name = f"clip_{int(payload.start_seconds)}s_{int(payload.end_seconds)}s{suffix}"
    storage_path = f"{original.project_id}/{clip_id}/{clip_name}"
    put_object(UPLOADS_BUCKET, storage_path, clip_bytes, content_type=original.mime_type)

    # Persist DB record for the new clip
    new_asset = await asset_repo.create(
        project_id=uuid.UUID(str(original.project_id)),
        file_name=clip_name,
        original_filename=clip_name,
        file_type=AssetType.VIDEO,
        mime_type=original.mime_type,
        storage_path=storage_path,
        size=len(clip_bytes),
    )

    url = signed_url(UPLOADS_BUCKET, storage_path)
    return ClipTrimResponse(
        clipped_asset_id=new_asset.id,
        download_url=url,
        duration_seconds=duration,
        file_size=len(clip_bytes),
    )


# ── AI Video Editing ───────────────────────────────────────────────────────────

@router.get("/ai-edit/presets", response_model=PresetListResponse)
async def list_edit_presets(
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[VideoEditService, Depends(get_video_edit_service)],
) -> PresetListResponse:
    """Return all available AI editing style presets."""
    return service.list_presets()


@router.post(
    "/ai-edit",
    response_model=VideoEditJobResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
async def start_ai_edit(
    payload: VideoEditRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[VideoEditService, Depends(get_video_edit_service)],
) -> VideoEditJobResponse:
    """
    Start an AI editing job for a video asset.
    Returns immediately with a job_id — poll GET /videos/ai-edit/{job_id} for status.
    """
    from app.core.errors import NotFoundError, ValidationError as MFValidationError
    try:
        return await service.start_edit(current_user.id, payload)
    except NotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except (ValueError, MFValidationError) as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)
        ) from exc


@router.get("/ai-edit/{job_id}", response_model=VideoEditJobResponse)
async def get_ai_edit_job(
    job_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[VideoEditService, Depends(get_video_edit_service)],
) -> VideoEditJobResponse:
    """Poll the status of a running or completed AI editing job."""
    from app.core.errors import NotFoundError
    try:
        return await service.get_job(current_user.id, job_id)
    except NotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
