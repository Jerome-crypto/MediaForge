"""Sync media intelligence runner for Dramatiq workers."""
from __future__ import annotations

import json
import uuid

from app.ai.media_intelligence.engine import MediaIntelligenceEngine
from app.core.logging import configure_logging, get_logger
from app.db.sync_session import sync_session_scope
from app.models.asset import Asset, AssetType
from app.repositories.media_intelligence import MediaIntelligenceRepository
from app.repositories.transcript import TranscriptRepository
from app.storage.minio import GENERATED_BUCKET, UPLOADS_BUCKET, get_object, put_object

log = get_logger("mediaforge.media_intelligence.runner")


class MediaIntelligenceRunner:
    def __init__(self) -> None:
        self._engine = MediaIntelligenceEngine()

    def run_analysis(self, asset_id: str) -> None:
        configure_logging()
        aid = uuid.UUID(asset_id)
        with sync_session_scope() as session:
            asset = session.get(Asset, aid)
            if asset is None:
                log.error("media_intelligence.asset_not_found", asset_id=asset_id)
                return

            if asset.file_type not in {AssetType.VIDEO.value, AssetType.IMAGE.value}:
                log.info(
                    "media_intelligence.skip_unsupported",
                    asset_id=asset_id,
                    file_type=asset.file_type,
                )
                return

            media_repo = MediaIntelligenceRepository(session)
            transcript_repo = TranscriptRepository(session)
            record = media_repo.get_by_asset_sync(aid)
            if record is None:
                record = media_repo.create_pending_sync(asset_id=aid, project_id=asset.project_id)

            media_repo.mark_processing_sync(record, progress=20)
            asset.processing_status = "processing"

            try:
                media_bytes = get_object(UPLOADS_BUCKET, asset.storage_path)
                transcript = transcript_repo.get_by_asset_sync(aid)
                transcript_text = transcript.content if transcript else None

                analysis = self._engine.analyze(
                    media_bytes=media_bytes,
                    filename=asset.original_filename,
                    file_type=asset.file_type,
                    project_id=asset.project_id,
                    media_record_id=record.id,
                    transcript_text=transcript_text,
                )
                media_repo.save_analysis_sync(record, analysis)

                key = f"{asset.project_id}/{record.id}/media_intelligence.json"
                put_object(
                    GENERATED_BUCKET,
                    key,
                    json.dumps(
                        {
                            "duration_seconds": analysis.duration_seconds,
                            "scene_count": len(analysis.scenes),
                            "highlight_count": len(analysis.highlights),
                            "ocr_count": len(analysis.ocr_entries),
                            "activity_types": [item.activity_type for item in analysis.activities],
                        },
                        ensure_ascii=False,
                    ).encode("utf-8"),
                    "application/json",
                )
                asset.processing_status = "completed"
                log.info("media_intelligence.analysis_complete", asset_id=asset_id)
            except Exception as exc:
                media_repo.mark_failed_sync(record, str(exc))
                asset.processing_status = "failed"
                log.exception("media_intelligence.analysis_failed", asset_id=asset_id)
                raise
