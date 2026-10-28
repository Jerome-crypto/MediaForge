"""Public media storage streaming router for local/direct storage access."""
from __future__ import annotations

import mimetypes
from pathlib import Path

from fastapi import APIRouter, HTTPException, Request, Response, status
from fastapi.responses import FileResponse, Response

from app.storage.minio import LOCAL_STORAGE_DIR, BUCKETS, get_object

router = APIRouter(prefix="/storage", tags=["storage"])


@router.get("/{bucket}/{key:path}")
async def get_storage_file(bucket: str, key: str, request: Request) -> Response:
    """Stream stored files directly (used for local development fallback and audio/video preview)."""
    if bucket not in BUCKETS:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Bucket {bucket} not found")

    clean_key = key.lstrip("/\\").replace("\\", "/")
    local_path = LOCAL_STORAGE_DIR / bucket / clean_key

    if local_path.exists() and local_path.is_file():
        mime_type, _ = mimetypes.guess_type(str(local_path))
        if not mime_type:
            ext = local_path.suffix.lower()
            if ext == ".wav":
                mime_type = "audio/wav"
            elif ext in [".mp3", ".mpeg"]:
                mime_type = "audio/mpeg"
            elif ext in [".mp4", ".m4v"]:
                mime_type = "video/mp4"
            elif ext == ".webm":
                mime_type = "audio/webm"
            else:
                mime_type = "application/octet-stream"
        return FileResponse(
            path=str(local_path),
            media_type=mime_type,
            filename=local_path.name,
        )

    # Try fetching from S3 / MinIO if present
    try:
        content = get_object(bucket, key)
        mime_type, _ = mimetypes.guess_type(key) or ("application/octet-stream", None)
        return Response(content=content, media_type=mime_type or "application/octet-stream")
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Object {key} not found in bucket {bucket}",
        )
