"""Pipeline runner — sync orchestration for Dramatiq workers."""
from __future__ import annotations

import json
import tempfile
import uuid
from pathlib import Path

from app.ai.ffmpeg.service import FFmpegService
from app.ai.whisper.service import WhisperService
from app.core.logging import configure_logging, get_logger
from app.db.sync_session import sync_session_scope
from app.models.asset import Asset, AssetType
from app.models.transcript import TranscriptStatus
from app.repositories.transcript import TranscriptRepository
from app.storage.minio import (
    GENERATED_BUCKET,
    TRANSCRIPTS_BUCKET,
    UPLOADS_BUCKET,
    download_file,
    get_object,
    put_object,
    upload_file,
)

log = get_logger("mediaforge.pipeline")


class PipelineRunner:
    """Synchronous content intelligence pipeline executed by background workers."""

    def __init__(self) -> None:
        self._ffmpeg = FFmpegService()
        self._whisper = WhisperService()

    def run_audio_extraction(self, asset_id: str) -> None:
        configure_logging()
        aid = uuid.UUID(asset_id)
        with sync_session_scope() as session:
            asset = session.get(Asset, aid)
            if asset is None:
                log.error("pipeline.asset_not_found", asset_id=asset_id)
                return
            if asset.file_type != AssetType.VIDEO.value:
                log.info("pipeline.skip_extraction", asset_id=asset_id, reason="not_video")
                return

            transcript_repo = TranscriptRepository(session)
            transcript = transcript_repo.get_by_asset_sync(aid)
            if transcript is None:
                transcript = transcript_repo.create_for_asset_sync(
                    asset_id=aid, project_id=asset.project_id
                )

            transcript.status = TranscriptStatus.EXTRACTING_AUDIO.value
            transcript.progress_percent = 10
            transcript.error_message = None
            asset.processing_status = "processing"
            transcript_repo.update_sync(transcript)

            try:
                with tempfile.TemporaryDirectory(prefix="mf-audio-extract-") as tmp:
                    tmp_dir = Path(tmp)
                    suffix = Path(asset.original_filename).suffix or ".mp4"
                    local_video = tmp_dir / f"video{suffix}"
                    local_wav = tmp_dir / "extracted.wav"

                    download_file(UPLOADS_BUCKET, asset.storage_path, local_video)
                    self._ffmpeg.extract_audio(local_video, local_wav)

                    audio_key = f"{asset.project_id}/{asset.id}/extracted.wav"
                    upload_file(local_wav, TRANSCRIPTS_BUCKET, audio_key, "audio/wav")

                asset.extracted_audio_path = audio_key
                transcript.progress_percent = 30
                transcript_repo.update_sync(transcript)
                session.flush()

                from app.workers.jobs.pipeline import transcription_job

                transcription_job.send(str(transcript.id))
                log.info("pipeline.audio_extracted", asset_id=asset_id, audio_key=audio_key)
            except Exception as exc:
                transcript.status = TranscriptStatus.FAILED.value
                transcript.error_message = str(exc)
                asset.processing_status = "failed"
                transcript_repo.update_sync(transcript)
                log.exception("pipeline.audio_extraction_failed", asset_id=asset_id)
                raise

    def run_transcription(self, transcript_id: str) -> None:
        configure_logging()
        tid = uuid.UUID(transcript_id)
        with sync_session_scope() as session:
            transcript_repo = TranscriptRepository(session)
            transcript = transcript_repo.get_by_id_sync(tid)
            if transcript is None:
                log.error("pipeline.transcript_not_found", transcript_id=transcript_id)
                return

            asset = session.get(Asset, transcript.asset_id)
            if asset is None:
                return

            transcript.status = TranscriptStatus.TRANSCRIBING.value
            transcript.progress_percent = 40
            transcript.error_message = None
            asset.processing_status = "processing"
            transcript_repo.update_sync(transcript)

            try:
                bucket = TRANSCRIPTS_BUCKET if asset.file_type == AssetType.VIDEO.value else UPLOADS_BUCKET
                path = asset.extracted_audio_path if asset.file_type == AssetType.VIDEO.value else asset.storage_path
                if not path:
                    raise ValueError("audio file path not available for transcription")

                with tempfile.NamedTemporaryFile(
                    suffix=Path(asset.original_filename).suffix or ".audio",
                    delete=False,
                ) as tmp:
                    audio_path = Path(tmp.name)

                try:
                    download_file(bucket, path, audio_path)
                    result = self._whisper.transcribe(audio_path)
                finally:
                    audio_path.unlink(missing_ok=True)

                text_key = f"{transcript.project_id}/{transcript.id}/transcript.txt"
                json_key = f"{transcript.project_id}/{transcript.id}/transcript.json"
                put_object(TRANSCRIPTS_BUCKET, text_key, result.text.encode("utf-8"), "text/plain")
                put_object(
                    TRANSCRIPTS_BUCKET,
                    json_key,
                    result.to_json().encode("utf-8"),
                    "application/json",
                )

                word_count = len(result.text.split())
                transcript.content = result.text
                transcript.language = result.language
                transcript.word_count = word_count
                transcript.duration = result.duration
                transcript.confidence_score = result.confidence_score
                transcript.text_storage_path = text_key
                transcript.json_storage_path = json_key
                transcript.status = TranscriptStatus.COMPLETED.value
                transcript.progress_percent = 70
                transcript_repo.update_sync(transcript)

                metadata_key = f"{transcript.project_id}/{transcript.id}/metadata.json"
                put_object(
                    GENERATED_BUCKET,
                    metadata_key,
                    json.dumps(
                        {
                            "language": result.language,
                            "duration": result.duration,
                            "confidence_score": result.confidence_score,
                            "word_count": word_count,
                        }
                    ).encode("utf-8"),
                    "application/json",
                )

                from app.workers.jobs.knowledge import knowledge_generation_job

                knowledge_generation_job.send(str(transcript.id))
                log.info("pipeline.transcribed", transcript_id=transcript_id)
            except Exception as exc:
                transcript.status = TranscriptStatus.FAILED.value
                transcript.error_message = str(exc)
                if asset:
                    asset.processing_status = "failed"
                transcript_repo.update_sync(transcript)
                log.exception("pipeline.transcription_failed", transcript_id=transcript_id)
                raise

    def run_intelligence_generation(self, transcript_id: str) -> None:
        """Legacy alias — delegates to knowledge generation."""
        from app.services.knowledge_runner import KnowledgeRunner

        KnowledgeRunner().run_full_generation(transcript_id)


def enqueue_content_intelligence_pipeline(asset_id: uuid.UUID, file_type: str) -> None:
    """Enqueue the appropriate first job for an uploaded audio/video asset."""
    from app.workers.jobs.pipeline import audio_extraction_job, transcription_job

    if file_type == AssetType.VIDEO.value:
        audio_extraction_job.send(str(asset_id))
    elif file_type == AssetType.AUDIO.value:
        with sync_session_scope() as session:
            asset = session.get(Asset, asset_id)
            if asset is None:
                return
            transcript_repo = TranscriptRepository(session)
            existing = transcript_repo.get_by_asset_sync(asset_id)
            if existing is None:
                transcript = transcript_repo.create_for_asset_sync(
                    asset_id=asset_id, project_id=asset.project_id
                )
            else:
                transcript = existing
            asset.processing_status = "processing"
            transcription_job.send(str(transcript.id))
