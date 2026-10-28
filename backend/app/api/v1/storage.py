"""Public media storage streaming router for local/direct storage access."""
from __future__ import annotations

import mimetypes
from pathlib import Path

from fastapi import APIRouter, HTTPException, Request, Response, status
from fastapi.responses import FileResponse, Response

from app.storage.minio import LOCAL_STORAGE_DIR, BUCKETS, get_object

router = APIRouter(prefix="/storage", tags=["storage"])


@router.api_route("/{bucket}/{key:path}", methods=["GET", "HEAD"])
async def get_storage_file(bucket: str, key: str, request: Request) -> Response:
    """Stream stored files directly (used for local development fallback and audio/video preview)."""
    if bucket not in BUCKETS:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Bucket {bucket} not found")

    clean_key = key.lstrip("/\\").replace("\\", "/")
    local_path = LOCAL_STORAGE_DIR / bucket / clean_key

    def _resolve_mime(path: Path) -> str:
        mime_type, _ = mimetypes.guess_type(str(path))
        if not mime_type:
            ext = path.suffix.lower()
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
        return mime_type

    if local_path.exists() and local_path.is_file():
        mime_type = _resolve_mime(local_path)
        return FileResponse(
            path=str(local_path),
            media_type=mime_type,
            filename=local_path.name,
            headers={"Accept-Ranges": "bytes"},
        )

    # Try fetching from S3 / MinIO if present and cache locally for Range/HEAD support
    try:
        content = get_object(bucket, key)
        local_path.parent.mkdir(parents=True, exist_ok=True)
        local_path.write_bytes(content)
        mime_type = _resolve_mime(local_path)
        return FileResponse(
            path=str(local_path),
            media_type=mime_type,
            filename=local_path.name,
            headers={"Accept-Ranges": "bytes"},
        )
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Object {key} not found in bucket {bucket}",
        )
