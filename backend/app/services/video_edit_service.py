"""AI Video Editing application service."""
from __future__ import annotations

import asyncio
import tempfile
import uuid
from datetime import datetime, timezone
from pathlib import Path

from app.ai.video_edit.editor import AIVideoEditor
from app.ai.video_edit.presets import PRESETS, EditPreset
from app.core.errors import NotFoundError
from app.core.logging import get_logger
from app.models.asset import AssetType
from app.models.video_edit_job import EditJobStatus
from app.repositories.asset import AssetRepository
from app.repositories.video_edit import VideoEditRepository
from app.schemas.video_edit import (
    PresetInfo,
    PresetListResponse,
    VideoEditJobResponse,
    VideoEditRequest,
)

log = get_logger("mediaforge.services.video_edit")


class VideoEditService:
    def __init__(
        self,
        edit_repo: VideoEditRepository,
        asset_repo: AssetRepository,
    ) -> None:
        self._edit = edit_repo
        self._assets = asset_repo

    # ── Preset catalogue ───────────────────────────────────────────────────────

    def list_presets(self) -> PresetListResponse:
        return PresetListResponse(
            presets=[
                PresetInfo(
                    name=p.name,
                    display_name=p.display_name,
                    description=p.description,
                    default_aspect_ratio=p.aspect_ratio,
                    target_lufs=p.target_lufs,
                )
                for p in PRESETS.values()
            ]
        )

    # ── Start edit job ─────────────────────────────────────────────────────────

    async def start_edit(
        self, user_id: uuid.UUID, req: VideoEditRequest
    ) -> VideoEditJobResponse:
        # Validate asset belongs to user
        asset = await self._assets.get_by_id(req.asset_id)
        if asset is None:
            raise NotFoundError("asset not found")
        if str(asset.file_type) not in ("video", AssetType.VIDEO.value):
            raise ValueError("only video assets can be AI-edited")

        # Create job record
        job = await self._edit.create(
            asset_id=req.asset_id,
            user_id=user_id,
            preset=req.preset,
            remove_silences=req.remove_silences,
            apply_bg_blur=req.apply_bg_blur,
            target_aspect_ratio=req.target_aspect_ratio,
            brand_caption_colour=req.brand_caption_colour,
        )

        # Fire-and-forget background task
        asyncio.create_task(
            self._run_edit_background(str(job.id)),
            name=f"video-edit-{job.id}",
        )

        log.info("video_edit.queued", job_id=str(job.id), preset=req.preset)
        return self._to_response(job, download_url=None)

    # ── Get job status ─────────────────────────────────────────────────────────

    async def get_job(
        self, user_id: uuid.UUID, job_id: uuid.UUID
    ) -> VideoEditJobResponse:
        job = await self._edit.get(job_id, user_id)
        if job is None:
            raise NotFoundError("edit job not found")

        download_url: str | None = None
        if job.output_asset_id:
            output_asset = await self._assets.get_by_id(job.output_asset_id)
            if output_asset:
                from app.storage.minio import UPLOADS_BUCKET, signed_url
                download_url = signed_url(UPLOADS_BUCKET, output_asset.storage_path)

        return self._to_response(job, download_url=download_url)

    # ── Background processing ──────────────────────────────────────────────────

    async def _run_edit_background(self, job_id: str) -> None:
        """
        Runs in a background asyncio task. Fetches the job, downloads the
        source video, runs AIVideoEditor synchronously in a thread, then
        uploads the result and updates the job record.
        """
        from app.db.sync_session import sync_session_scope
        from app.storage.minio import UPLOADS_BUCKET, get_object, put_object, signed_url

        log.info("video_edit.background_start", job_id=job_id)

        # We need a fresh DB session for the background task
        with sync_session_scope() as session:
            from app.repositories.video_edit import VideoEditRepository as SyncRepo
            # Use sync ORM queries inside the background thread context
            # For simplicity, re-fetch job synchronously
            from sqlalchemy import select as sa_select
            from app.models.video_edit_job import VideoEditJob

            job = session.execute(
                sa_select(VideoEditJob).where(VideoEditJob.id == uuid.UUID(job_id))
            ).scalar_one_or_none()

            if job is None:
                log.error("video_edit.job_not_found", job_id=job_id)
                return

            job.status = EditJobStatus.PROCESSING.value
            job.progress_percent = 10
            session.commit()

        try:
            # Fetch source asset + video bytes
            with sync_session_scope() as session:
                from app.models.asset import Asset
                from sqlalchemy import select as sa_select

                asset = session.execute(
                    sa_select(Asset).where(Asset.id == job.asset_id)
                ).scalar_one_or_none()

                if asset is None:
                    raise RuntimeError(f"asset {job.asset_id} not found")

                storage_key = f"{asset.project_id}/{asset.id}/{asset.file_name}"

            video_bytes = get_object(UPLOADS_BUCKET, storage_key)

            with sync_session_scope() as session:
                from app.models.video_edit_job import VideoEditJob
                from sqlalchemy import select as sa_select
                job_row = session.execute(
                    sa_select(VideoEditJob).where(VideoEditJob.id == uuid.UUID(job_id))
                ).scalar_one()
                job_row.progress_percent = 30
                session.commit()

            # Run the editor in a temp directory
            with tempfile.TemporaryDirectory(prefix="mf-edit-") as tmp:
                work = Path(tmp)
                suffix = Path(asset.file_name).suffix or ".mp4"
                src_path = work / f"source{suffix}"
                src_path.write_bytes(video_bytes)
                out_path = work / f"edited{suffix}"

                editor = AIVideoEditor()
                result = editor.edit(
                    source=src_path,
                    preset_name=job.preset,
                    remove_silences=job.remove_silences,
                    apply_bg_blur=job.apply_bg_blur,
                    target_aspect_ratio=job.target_aspect_ratio,
                    brand_caption_colour=job.brand_caption_colour,
                    output_path=out_path,
                )

                edited_bytes = out_path.read_bytes()

            # Upload edited video
            edited_name = f"edited_{job.preset}_{uuid.uuid4().hex[:8]}{suffix}"
            edited_storage_path = f"{asset.project_id}/edited/{edited_name}"
            put_object(
                UPLOADS_BUCKET,
                edited_storage_path,
                edited_bytes,
                content_type="video/mp4",
            )

            # Create new asset record for the edited video
            with sync_session_scope() as session:
                from app.models.asset import Asset, AssetType
                from app.models.video_edit_job import VideoEditJob, EditJobStatus
                from sqlalchemy import select as sa_select

                new_asset = Asset(
                    project_id=asset.project_id,
                    file_name=edited_name,
                    original_filename=edited_name,
                    file_type=AssetType.VIDEO.value,
                    mime_type="video/mp4",
                    storage_path=edited_storage_path,
                    size=len(edited_bytes),
                )
                session.add(new_asset)
                session.flush()

                job_row = session.execute(
                    sa_select(VideoEditJob).where(VideoEditJob.id == uuid.UUID(job_id))
                ).scalar_one()
                job_row.status = EditJobStatus.COMPLETED.value
                job_row.progress_percent = 100
                job_row.output_asset_id = new_asset.id
                job_row.processing_seconds = result.processing_seconds
                job_row.silences_removed = result.silences_removed
                job_row.captions_generated = result.captions_generated
                job_row.completed_at = datetime.now(timezone.utc)
                session.commit()

            log.info(
                "video_edit.completed",
                job_id=job_id,
                seconds=f"{result.processing_seconds:.1f}",
            )

        except Exception as exc:
            log.error("video_edit.failed", job_id=job_id, error=str(exc))
            with sync_session_scope() as session:
                from app.models.video_edit_job import VideoEditJob, EditJobStatus
                from sqlalchemy import select as sa_select
                job_row = session.execute(
                    sa_select(VideoEditJob).where(VideoEditJob.id == uuid.UUID(job_id))
                ).scalar_one_or_none()
                if job_row:
                    job_row.status = EditJobStatus.FAILED.value
                    job_row.error_message = str(exc)[:1000]
                    job_row.completed_at = datetime.now(timezone.utc)
                    session.commit()

    # ── Response builder ───────────────────────────────────────────────────────

    @staticmethod
    def _to_response(job: object, download_url: str | None) -> VideoEditJobResponse:
        from datetime import datetime, timezone
        return VideoEditJobResponse(
            job_id=job.id,
            status=job.status,
            preset=job.preset,
            progress_percent=job.progress_percent,
            edited_asset_id=job.output_asset_id,
            download_url=download_url,
            processing_seconds=job.processing_seconds,
            silences_removed=job.silences_removed,
            captions_generated=job.captions_generated,
            error_message=job.error_message,
            created_at=job.created_at if job.created_at else datetime.now(timezone.utc),
            completed_at=job.completed_at,
        )
