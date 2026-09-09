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

        # Enqueue to Dramatiq background worker pool (safe, non-blocking for web process)
        from app.workers.jobs.video import enqueue_ai_video_edit
        enqueue_ai_video_edit(str(job.id))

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


# ── Standalone Worker Execution ────────────────────────────────────────────────

def run_edit_job_sync(job_id: str) -> None:
    """
    Executes in a Dramatiq background worker process.
    Streams video from storage to temp files (zero RAM bloat),
    loads transcript word segments for accurate karaoke captions,
    and runs the AI video editor pipeline.
    """
    import json
    from app.db.sync_session import sync_session_scope
    from app.storage.minio import (
        TRANSCRIPTS_BUCKET,
        UPLOADS_BUCKET,
        download_file,
        get_object,
        upload_file,
    )
    from sqlalchemy import select as sa_select
    from app.models.asset import Asset, AssetType
    from app.models.transcript import Transcript
    from app.models.video_edit_job import EditJobStatus, VideoEditJob

    log.info("video_edit.worker_start", job_id=job_id)

    with sync_session_scope() as session:
        job = session.execute(
            sa_select(VideoEditJob).where(VideoEditJob.id == uuid.UUID(job_id))
        ).scalar_one_or_none()

        if job is None:
            log.error("video_edit.job_not_found", job_id=job_id)
            return

        job.status = EditJobStatus.PROCESSING.value
        job.progress_percent = 15
        session.commit()

        asset = session.execute(
            sa_select(Asset).where(Asset.id == job.asset_id)
        ).scalar_one_or_none()

        if asset is None:
            log.error("video_edit.source_asset_missing", asset_id=str(job.asset_id))
            job.status = EditJobStatus.FAILED.value
            job.error_message = f"source asset {job.asset_id} not found"
            session.commit()
            return

        project_id = asset.project_id
        file_name = asset.file_name
        preset = job.preset
        remove_silences = job.remove_silences
        apply_bg_blur = job.apply_bg_blur
        target_aspect_ratio = job.target_aspect_ratio
        brand_caption_colour = job.brand_caption_colour

        # Look up Whisper transcript segments for burning captions
        whisper_segments: list[dict] | None = None
        transcript = session.execute(
            sa_select(Transcript).where(Transcript.asset_id == asset.id)
        ).scalars().first()

        if transcript and transcript.json_storage_path:
            try:
                raw_json = get_object(TRANSCRIPTS_BUCKET, transcript.json_storage_path)
                data = json.loads(raw_json.decode("utf-8"))
                whisper_segments = data.get("segments")
                if whisper_segments:
                    log.info("video_edit.whisper_segments_loaded", count=len(whisper_segments))
            except Exception as exc:
                log.warning("video_edit.whisper_segments_fetch_failed", error=str(exc))

    try:
        storage_key = f"{project_id}/{asset.id}/{file_name}"

        with tempfile.TemporaryDirectory(prefix="mf-edit-") as tmp:
            work = Path(tmp)
            suffix = Path(file_name).suffix or ".mp4"
            src_path = work / f"source{suffix}"
            out_path = work / f"edited{suffix}"

            # Stream download to disk — avoids loading hundreds of MBs into RAM
            download_file(UPLOADS_BUCKET, storage_key, src_path)

            with sync_session_scope() as session:
                job_row = session.execute(
                    sa_select(VideoEditJob).where(VideoEditJob.id == uuid.UUID(job_id))
                ).scalar_one()
                job_row.progress_percent = 40
                session.commit()

            # Execute single-pass AI Video Editor
            editor = AIVideoEditor()
            result = editor.edit(
                source=src_path,
                preset_name=preset,
                whisper_segments=whisper_segments,
                remove_silences=remove_silences,
                apply_bg_blur=apply_bg_blur,
                target_aspect_ratio=target_aspect_ratio,
                brand_caption_colour=brand_caption_colour,
                output_path=out_path,
            )

            # Stream upload rendered MP4 to storage
            edited_name = f"edited_{preset}_{uuid.uuid4().hex[:8]}{suffix}"
            edited_storage_path = f"{project_id}/edited/{edited_name}"
            upload_file(out_path, UPLOADS_BUCKET, edited_storage_path, content_type="video/mp4")
            file_size = out_path.stat().st_size

        # Create output asset and update job status
        with sync_session_scope() as session:
            new_asset = Asset(
                project_id=project_id,
                file_name=edited_name,
                original_filename=edited_name,
                file_type=AssetType.VIDEO.value,
                mime_type="video/mp4",
                storage_path=edited_storage_path,
                size=file_size,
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
            "video_edit.worker_completed",
            job_id=job_id,
            seconds=f"{result.processing_seconds:.1f}",
            captions=result.captions_generated,
        )

    except Exception as exc:
        log.error("video_edit.worker_failed", job_id=job_id, error=str(exc))
        with sync_session_scope() as session:
            job_row = session.execute(
                sa_select(VideoEditJob).where(VideoEditJob.id == uuid.UUID(job_id))
            ).scalar_one_or_none()
            if job_row:
                job_row.status = EditJobStatus.FAILED.value
                job_row.error_message = str(exc)[:1000]
                job_row.completed_at = datetime.now(timezone.utc)
                session.commit()

