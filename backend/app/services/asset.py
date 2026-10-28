"""Asset service — uploads, metadata, signed URLs."""
from __future__ import annotations

import mimetypes
import uuid
from pathlib import Path
from typing import Any

from fastapi import UploadFile

from app.core.errors import NotFoundError, ValidationError
from app.core.logging import get_logger
from app.models.asset import Asset, AssetType
from app.repositories.asset import AssetRepository
from app.repositories.project import ProjectRepository
from app.schemas.asset import (
    AssetListResponse,
    AssetResponse,
    ConfirmUploadRequest,
    PresignedUploadRequest,
    PresignedUploadResponse,
)
from app.storage.minio import UPLOADS_BUCKET, put_object, signed_url

log = get_logger("mediaforge.services.asset")

# Extension and MIME fallbacks for document detection.
_DOCUMENT_EXTENSIONS = {
    ".pdf",
    ".doc",
    ".docx",
    ".txt",
    ".md",
    ".rtf",
    ".odt",
    ".xls",
    ".xlsx",
    ".ppt",
    ".pptx",
    ".csv",
}

_DOCUMENT_MIME_PREFIXES = (
    "application/pdf",
    "application/msword",
    "application/vnd.",
    "text/",
)


class AssetService:
    MAX_UPLOAD_BYTES = 4 * 1024 * 1024 * 1024  # 4 GB

    def __init__(
        self,
        asset_repo: AssetRepository,
        project_repo: ProjectRepository,
    ) -> None:
        self._assets = asset_repo
        self._projects = project_repo

    async def get_presigned_upload(
        self, owner_id: uuid.UUID, req: PresignedUploadRequest
    ) -> PresignedUploadResponse:
        """Generate a presigned PUT URL allowing the client to upload directly to storage."""
        project = await self._projects.get_by_id_for_owner(req.project_id, owner_id)
        if project is None:
            raise NotFoundError("project not found")

        if req.size_bytes > self.MAX_UPLOAD_BYTES:
            raise ValidationError("file exceeds maximum upload size")

        asset_id = uuid.uuid4()
        safe_name = self._safe_filename(req.filename)
        storage_path = f"{req.project_id}/{asset_id}/{safe_name}"

        from app.storage.minio import presigned_put_url
        url = presigned_put_url(UPLOADS_BUCKET, storage_path, content_type=req.content_type)

        return PresignedUploadResponse(
            asset_id=asset_id,
            project_id=req.project_id,
            storage_path=storage_path,
            upload_url=url,
            http_method="PUT",
            headers={"Content-Type": req.content_type},
        )

    async def confirm_upload(
        self, owner_id: uuid.UUID, req: ConfirmUploadRequest
    ) -> AssetResponse:
        """Register the asset in the database after the client completes a direct upload."""
        project = await self._projects.get_by_id_for_owner(req.project_id, owner_id)
        if project is None:
            raise NotFoundError("project not found")

        file_type = self._detect_asset_type(req.mime_type, req.original_filename)

        asset = await self._assets.create(
            project_id=req.project_id,
            file_name=req.file_name,
            original_filename=req.original_filename,
            file_type=file_type,
            mime_type=req.mime_type,
            storage_path=req.storage_path,
            size=req.size,
        )
        response = self._to_response(asset)

        if file_type in (AssetType.AUDIO, AssetType.VIDEO):
            try:
                from app.services.pipeline_runner import enqueue_content_intelligence_pipeline
                enqueue_content_intelligence_pipeline(asset.id, file_type.value)
            except Exception as exc:
                log.warning("asset.pipeline_enqueue_offline", error=str(exc))

        return response

    async def upload_asset(
        self,
        owner_id: uuid.UUID,
        project_id: uuid.UUID,
        upload: UploadFile,
    ) -> AssetResponse:
        project = await self._projects.get_by_id_for_owner(project_id, owner_id)
        if project is None:
            raise NotFoundError("project not found")

        if not upload.filename:
            raise ValidationError("filename is required")

        mime_type = upload.content_type or mimetypes.guess_type(upload.filename)[0] or "application/octet-stream"
        file_type = self._detect_asset_type(mime_type, upload.filename)

        asset_id = uuid.uuid4()
        safe_name = self._safe_filename(upload.filename)
        storage_path = f"{project_id}/{asset_id}/{safe_name}"

        # Stream upload to disk in 1MB chunks to prevent memory bloat
        import tempfile
        from app.storage.minio import upload_file

        tmp = tempfile.NamedTemporaryFile(prefix="mf-upload-", delete=False)
        tmp_path = Path(tmp.name)
        total_read = 0
        try:
            while chunk := await upload.read(1024 * 1024):
                total_read += len(chunk)
                if total_read > self.MAX_UPLOAD_BYTES:
                    raise ValidationError("file exceeds maximum upload size (max 4GB)")
                tmp.write(chunk)
            tmp.close()

            if total_read == 0:
                raise ValidationError("file is empty")

            upload_file(tmp_path, UPLOADS_BUCKET, storage_path, content_type=mime_type)
        finally:
            try:
                tmp.close()
            except Exception:
                pass
            tmp_path.unlink(missing_ok=True)

        asset = await self._assets.create(
            project_id=project_id,
            file_name=safe_name,
            original_filename=upload.filename,
            file_type=file_type,
            mime_type=mime_type,
            storage_path=storage_path,
            size=total_read,
        )
        response = self._to_response(asset)

        if file_type in (AssetType.AUDIO, AssetType.VIDEO):
            try:
                from app.services.pipeline_runner import enqueue_content_intelligence_pipeline
                enqueue_content_intelligence_pipeline(asset.id, file_type.value)
            except Exception as exc:
                log.warning("asset.pipeline_enqueue_offline", error=str(exc))

        return response

    async def get_asset(self, owner_id: uuid.UUID, asset_id: uuid.UUID) -> AssetResponse:
        asset = await self._assets.get_by_id_for_owner(asset_id, owner_id)
        if asset is None:
            raise NotFoundError("asset not found")
        return self._to_response(asset)

    async def list_project_assets(
        self, owner_id: uuid.UUID, project_id: uuid.UUID
    ) -> AssetListResponse:
        project = await self._projects.get_by_id_for_owner(project_id, owner_id)
        if project is None:
            raise NotFoundError("project not found")

        items = await self._assets.list_for_project(project_id, owner_id)
        return AssetListResponse(
            items=[self._to_response(a) for a in items],
            total=len(items),
        )

    async def delete_asset(self, owner_id: uuid.UUID, asset_id: uuid.UUID) -> None:
        asset = await self._assets.get_by_id_for_owner(asset_id, owner_id)
        if asset is None:
            raise NotFoundError("asset not found")
        await self._assets.delete(asset)

    async def get_user_storage_stats(self, owner_id: uuid.UUID) -> dict[str, Any]:
        stats = await self._assets.get_user_storage_stats(owner_id)
        used_bytes = stats["used_bytes"]
        used_gb = round(used_bytes / (1024 ** 3), 3)
        return {
            "used_bytes": used_bytes,
            "used_gb": used_gb,
            "total_gb": 10.0,
            "file_count": stats["file_count"],
        }

    def _to_response(self, asset: Asset) -> AssetResponse:
        return AssetResponse(
            id=asset.id,
            project_id=asset.project_id,
            file_name=asset.file_name,
            original_filename=asset.original_filename,
            file_type=asset.file_type,
            mime_type=asset.mime_type,
            size=asset.size,
            download_url=signed_url(UPLOADS_BUCKET, asset.storage_path),
            created_at=asset.created_at,
        )

    @staticmethod
    def _detect_asset_type(mime_type: str, filename: str) -> AssetType:
        mime = mime_type.lower()
        if mime.startswith("video/"):
            return AssetType.VIDEO
        if mime.startswith("audio/"):
            return AssetType.AUDIO
        if mime.startswith("image/"):
            return AssetType.IMAGE

        ext = Path(filename).suffix.lower()
        if ext in _DOCUMENT_EXTENSIONS:
            return AssetType.DOCUMENT
        if any(mime.startswith(prefix) for prefix in _DOCUMENT_MIME_PREFIXES):
            return AssetType.DOCUMENT

        raise ValidationError(
            f"unsupported file type: {mime_type}. Supported: video, audio, image, document"
        )

    @staticmethod
    def _safe_filename(filename: str) -> str:
        name = Path(filename).name
        return name.replace(" ", "_") or "upload"
