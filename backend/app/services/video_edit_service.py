"""AI Video Editing application service."""
from __future__ import annotations

import asyncio
import subprocess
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
        # Determine primary asset and all clip IDs
        asset_ids = req.asset_ids or ([req.asset_id] if req.asset_id else [])
        if not asset_ids:
            raise ValidationError("At least one video asset must be provided for AI editing")

        primary_asset_id = asset_ids[0]
        primary_asset = await self._assets.get_by_id(primary_asset_id)
        if primary_asset is None:
            raise NotFoundError("primary asset not found")
        if str(primary_asset.file_type) not in ("video", AssetType.VIDEO.value):
            raise ValidationError("only video assets can be AI-edited")

        # Validate remaining clips if multiple provided
        for aid in asset_ids[1:]:
            a = await self._assets.get_by_id(aid)
            if a is None:
                raise NotFoundError(f"clip asset {aid} not found")
            if str(a.file_type) not in ("video", AssetType.VIDEO.value):
                raise ValidationError(f"asset {aid} is not a video")

        import json
        # Pack multi-clip sequence, custom caption style, music volume, retake pruning, and motion graphics
        metadata_payload = {
            "asset_ids": [str(a) for a in asset_ids],
            "caption_style": req.caption_style,
            "music_volume": req.music_volume,
            "prune_retakes": req.prune_retakes,
            "motion_graphics": req.motion_graphics.model_dump() if req.motion_graphics else None,
        }
        motion_graphics_json = json.dumps(metadata_payload)

        # Create job record
        job = await self._edit.create(
            asset_id=primary_asset_id,
            user_id=user_id,
            preset=req.preset,
            remove_silences=req.remove_silences,
            apply_bg_blur=req.apply_bg_blur,
            target_aspect_ratio=req.target_aspect_ratio,
            brand_caption_colour=req.brand_caption_colour,
            motion_graphics_json=motion_graphics_json,
            music_mood=req.music_mood,
        )

        # Enqueue to Dramatiq background worker pool or in-process fallback thread
        dispatched = False
        try:
            from app.workers.jobs.video import enqueue_ai_video_edit
            enqueue_ai_video_edit(str(job.id))
            dispatched = True
        except Exception as exc:
            log.warning("video_edit.enqueue_failed", error=str(exc))

        from app.core.config import get_settings
        if not dispatched or getattr(get_settings(), "worker_sync_fallback", True):
            asyncio.create_task(asyncio.to_thread(run_edit_job_sync, str(job.id)))

        log.info("video_edit.queued", job_id=str(job.id), preset=req.preset, clips=len(asset_ids))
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
        import json

        retakes_pruned = 0
        mg_json = getattr(job, "motion_graphics_json", None)
        if mg_json:
            try:
                meta = json.loads(mg_json)
                if isinstance(meta, dict):
                    retakes_pruned = int(meta.get("retakes_pruned", 0))
            except Exception:
                pass

        return VideoEditJobResponse(
            job_id=job.id,
            status=job.status,
            preset=job.preset,
            progress_percent=job.progress_percent,
            edited_asset_id=job.output_asset_id,
            download_url=download_url,
            processing_seconds=job.processing_seconds,
            silences_removed=job.silences_removed,
            retakes_pruned=retakes_pruned,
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
    from app.core.config import ensure_ffmpeg_in_path
    ensure_ffmpeg_in_path()

    log.info("video_edit.worker_start", job_id=job_id)

    with sync_session_scope() as session:
        job = session.execute(
            sa_select(VideoEditJob).where(VideoEditJob.id == uuid.UUID(job_id))
        ).scalar_one_or_none()

        if job is None:
            log.error("video_edit.job_not_found", job_id=job_id)
            return

        if job.status == EditJobStatus.COMPLETED.value:
            log.info("video_edit.job_already_completed", job_id=job_id)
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
        asset_id = asset.id
        file_name = asset.file_name
        storage_key = asset.storage_path
        preset = job.preset
        remove_silences = job.remove_silences
        apply_bg_blur = job.apply_bg_blur
        target_aspect_ratio = job.target_aspect_ratio
        brand_caption_colour = job.brand_caption_colour
        motion_graphics_json_raw = job.motion_graphics_json
        music_mood = job.music_mood

        # Unpack metadata payload (multi-clip asset_ids, caption style, music volume, motion graphics)
        raw_meta: dict = {}
        if motion_graphics_json_raw:
            try:
                parsed = json.loads(motion_graphics_json_raw)
                if isinstance(parsed, dict):
                    raw_meta = parsed
            except Exception:
                raw_meta = {}

        if "asset_ids" in raw_meta:
            clip_id_strs = raw_meta.get("asset_ids") or [str(asset.id)]
            caption_style_name = raw_meta.get("caption_style")
            music_volume = float(raw_meta.get("music_volume") or 0.38)
            prune_retakes = bool(raw_meta.get("prune_retakes", True))
            mg_dict = raw_meta.get("motion_graphics")
        else:
            clip_id_strs = [str(asset.id)]
            caption_style_name = None
            music_volume = 0.38
            prune_retakes = True
            mg_dict = raw_meta if raw_meta else None

        # Fetch all clip records in exact requested order
        clip_records: list[tuple[str, str]] = []  # (storage_path, file_name)
        for c_id_str in clip_id_strs:
            try:
                c_uuid = uuid.UUID(c_id_str)
                c_asset = session.execute(
                    sa_select(Asset).where(Asset.id == c_uuid)
                ).scalar_one_or_none()
                if c_asset:
                    clip_records.append((c_asset.storage_path, c_asset.file_name))
            except Exception as c_err:
                log.warning("video_edit.clip_lookup_failed", clip_id=c_id_str, error=str(c_err))

        if not clip_records:
            clip_records = [(storage_key, file_name)]

        # Look up Whisper transcript segments for burning captions (only if single clip)
        whisper_segments: list[dict] | None = None
        if len(clip_records) == 1:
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

        with tempfile.TemporaryDirectory(prefix="mf-edit-") as tmp:
            work = Path(tmp)
            suffix = Path(file_name).suffix or ".mp4"
            src_path = work / f"source{suffix}"
            out_path = work / f"edited{suffix}"

            if len(clip_records) == 1:
                # Stream download to disk — avoids loading hundreds of MBs into RAM
                download_file(UPLOADS_BUCKET, clip_records[0][0], src_path)
            else:
                # Multi-clip download and seamless normalization / concatenation
                log.info("video_edit.multi_clip_concat_start", count=len(clip_records))
                downloaded_clips = []
                for idx, (c_key, c_name) in enumerate(clip_records):
                    c_ext = Path(c_name).suffix or ".mp4"
                    c_file = work / f"raw_clip_{idx}{c_ext}"
                    download_file(UPLOADS_BUCKET, c_key, c_file)
                    downloaded_clips.append(c_file)

                normalized_clips = []
                # Target dimensions based on aspect ratio
                tw, th = (1080, 1920) if target_aspect_ratio == "9:16" else (1920, 1080)
                vf_norm = f"scale={tw}:{th}:force_original_aspect_ratio=decrease,pad={tw}:{th}:(ow-iw)/2:(oh-ih)/2,setsar=1,fps=30"

                for idx, c_file in enumerate(downloaded_clips):
                    norm_path = work / f"norm_{idx}.mp4"
                    has_a = False
                    try:
                        probe_res = subprocess.run([
                            "ffprobe", "-v", "error", "-select_streams", "a:0",
                            "-show_entries", "stream=codec_type", "-of", "default=noprint_wrappers=1:nokey=1",
                            str(c_file)
                        ], capture_output=True, text=True, timeout=10)
                        has_a = bool(probe_res.stdout.strip())
                    except Exception:
                        has_a = False

                    cmd = ["ffmpeg", "-y", "-i", str(c_file)]
                    if not has_a:
                        cmd.extend([
                            "-f", "lavfi", "-i", "anullsrc=channel_layout=stereo:sample_rate=44100",
                            "-vf", vf_norm,
                            "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
                            "-c:a", "aac", "-b:a", "192k", "-shortest",
                            str(norm_path)
                        ])
                    else:
                        cmd.extend([
                            "-vf", vf_norm,
                            "-af", "aformat=sample_rates=44100:channel_layouts=stereo",
                            "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
                            "-c:a", "aac", "-b:a", "192k",
                            str(norm_path)
                        ])
                    subprocess.run(cmd, check=True, capture_output=True, timeout=300)
                    normalized_clips.append(norm_path)

                # Concatenate all normalized clips seamlessly
                concat_list_file = work / "concat_list.txt"
                with open(concat_list_file, "w", encoding="utf-8") as f:
                    for nc in normalized_clips:
                        f.write(f"file '{nc.as_posix()}'\n")

                subprocess.run([
                    "ffmpeg", "-y", "-f", "concat", "-safe", "0",
                    "-i", str(concat_list_file),
                    "-c", "copy",
                    str(src_path)
                ], check=True, capture_output=True, timeout=300)
                log.info("video_edit.multi_clip_concat_complete", count=len(normalized_clips))

            # On-the-fly transcription if transcript is not pre-cached and captions requested
            if whisper_segments is None and brand_caption_colour != "DISABLED":
                try:
                    with sync_session_scope() as session:
                        job_row = session.execute(
                            sa_select(VideoEditJob).where(VideoEditJob.id == uuid.UUID(job_id))
                        ).scalar_one()
                        job_row.progress_percent = 25
                        session.commit()

                    # Probe if video contains an audio stream
                    has_audio = False
                    try:
                        probe_cmd = [
                            "ffprobe", "-v", "error",
                            "-select_streams", "a:0",
                            "-show_entries", "stream=codec_type",
                            "-of", "default=noprint_wrappers=1:nokey=1",
                            str(src_path),
                        ]
                        probe_res = subprocess.run(probe_cmd, capture_output=True, text=True, timeout=10)
                        has_audio = bool(probe_res.stdout.strip())
                        log.info("video_edit.audio_probe_result", has_audio=has_audio, stdout=probe_res.stdout.strip(), stderr=probe_res.stderr.strip())
                    except Exception as probe_err:
                        log.warning("video_edit.audio_probe_error", error=str(probe_err))
                        has_audio = False

                    if not has_audio:
                        log.info("video_edit.no_audio_track_skipping_captions", asset_id=str(asset_id))
                    else:
                        log.info("video_edit.transcribing_on_the_fly", asset_id=str(asset_id))
                        caption_audio = work / "audio_for_transcription.wav"
                        subprocess.run(
                            [
                                "ffmpeg", "-y",
                                "-i", str(src_path),
                                "-vn",
                                "-acodec", "pcm_s16le",
                                "-ar", "16000",
                                "-ac", "1",
                                str(caption_audio),
                            ],
                            check=True,
                            capture_output=True,
                            timeout=120,
                        )
                        if caption_audio.exists() and caption_audio.stat().st_size > 1000:
                            from app.ai.whisper.service import WhisperService
                            whisper_res = WhisperService().transcribe(caption_audio)
                            if whisper_res.segments:
                                whisper_segments = [
                                    {
                                        "start": s.start,
                                        "end": s.end,
                                        "text": s.text,
                                        "words": getattr(s, "words", None) or [],
                                    }
                                    for s in whisper_res.segments
                                ]
                                log.info(
                                    "video_edit.on_the_fly_transcription_done",
                                    segments=len(whisper_segments),
                                    text_sample=whisper_res.text[:60],
                                )
                                # Cache transcript to MinIO and database
                                try:
                                    from app.storage.minio import put_object
                                    t_json_bytes = whisper_res.to_json().encode("utf-8")
                                    t_key = f"{project_id}/transcripts/{asset_id}.json"
                                    put_object(TRANSCRIPTS_BUCKET, t_key, t_json_bytes, content_type="application/json")
                                    with sync_session_scope() as session:
                                        t_row = session.execute(
                                            sa_select(Transcript).where(Transcript.asset_id == asset_id)
                                        ).scalars().first()
                                        if not t_row:
                                            t_row = Transcript(
                                                asset_id=asset_id,
                                                project_id=project_id,
                                                language=whisper_res.language,
                                                content=whisper_res.text,
                                                word_count=len(whisper_res.text.split()),
                                                duration=whisper_res.duration,
                                                confidence_score=whisper_res.confidence_score,
                                                status="completed",
                                                json_storage_path=t_key,
                                            )
                                            session.add(t_row)
                                        else:
                                            t_row.content = whisper_res.text
                                            t_row.word_count = len(whisper_res.text.split())
                                            t_row.duration = whisper_res.duration
                                            t_row.confidence_score = whisper_res.confidence_score
                                            t_row.status = "completed"
                                            t_row.json_storage_path = t_key
                                        session.commit()
                                except Exception as cache_err:
                                    log.warning("video_edit.transcript_cache_failed", error=str(cache_err))
                except Exception as exc:
                    log.warning("video_edit.on_the_fly_transcription_failed", error=str(exc))

            with sync_session_scope() as session:
                job_row = session.execute(
                    sa_select(VideoEditJob).where(VideoEditJob.id == uuid.UUID(job_id))
                ).scalar_one()
                job_row.progress_percent = 50
                session.commit()

            # Parse motion graphics config
            motion_graphics = None
            if mg_dict:
                try:
                    from app.ai.video_edit.motion_graphics import MotionGraphicsConfig
                    motion_graphics = MotionGraphicsConfig(**mg_dict)
                except Exception as mg_err:
                    log.warning("video_edit.motion_graphics_parse_error", error=str(mg_err))

            # Execute single-pass AI Video Editor
            editor = AIVideoEditor()
            result = editor.edit(
                source=src_path,
                preset_name=preset,
                whisper_segments=whisper_segments,
                remove_silences=remove_silences,
                prune_retakes=prune_retakes,
                apply_bg_blur=apply_bg_blur,
                target_aspect_ratio=target_aspect_ratio,
                brand_caption_colour=brand_caption_colour,
                caption_style_name=caption_style_name,
                motion_graphics=motion_graphics,
                music_mood=music_mood,
                music_volume=music_volume,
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

            # Persist retakes_pruned in motion_graphics_json
            try:
                raw_meta["retakes_pruned"] = result.retakes_pruned
                job_row.motion_graphics_json = json.dumps(raw_meta)
            except Exception:
                pass

            session.commit()

        log.info(
            "video_edit.worker_completed",
            job_id=job_id,
            seconds=f"{result.processing_seconds:.1f}",
            captions=result.captions_generated,
            retakes_pruned=result.retakes_pruned,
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

