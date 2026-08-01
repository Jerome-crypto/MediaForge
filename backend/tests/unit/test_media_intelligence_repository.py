"""Unit tests for media intelligence repository."""
from __future__ import annotations

import pytest

from app.ai.media_intelligence.schemas import (
    ActivityPlan,
    HighlightPlan,
    MediaAnalysisResult,
    OCRPlan,
    ScenePlan,
    SpeakerPlan,
    TimelineEntryPlan,
)
from app.models.asset import Asset, AssetType
from app.models.project import Project
from app.repositories.media_intelligence import MediaIntelligenceRepository


@pytest.mark.asyncio
async def test_media_intelligence_repository_save_analysis(db_session, test_user):
    project = Project(owner_id=test_user.id, title="Media Intel")
    db_session.add(project)
    await db_session.flush()
    asset = Asset(
        project_id=project.id,
        file_name="event.mp4",
        original_filename="event.mp4",
        file_type=AssetType.VIDEO.value,
        mime_type="video/mp4",
        storage_path="p/event.mp4",
        size=1000,
    )
    db_session.add(asset)
    await db_session.flush()

    repo = MediaIntelligenceRepository(db_session)
    record = await repo.create_pending(asset_id=asset.id, project_id=project.id)
    await db_session.refresh(record, attribute_names=["jobs"])
    analysis = MediaAnalysisResult(
        duration_seconds=120.0,
        scenes=[
            ScenePlan(
                rank=1,
                start_seconds=0.0,
                end_seconds=60.0,
                duration_seconds=60.0,
                description="Scene 1",
                visual_description="Training workshop",
                face_count=4,
                emotion_label="engagement",
                emotion_confidence=0.7,
            )
        ],
        activities=[
            ActivityPlan(
                activity_type="training",
                start_seconds=0.0,
                end_seconds=120.0,
                confidence=0.8,
                description="Training session",
            )
        ],
        highlights=[
            HighlightPlan(
                start_seconds=0.0,
                end_seconds=60.0,
                title="Opening",
                reason="engagement",
                confidence=0.7,
            )
        ],
        ocr_entries=[OCRPlan(detected_text="Welcome", timestamp_seconds=5.0, confidence=0.7)],
        speakers=[
            SpeakerPlan(
                speaker_label="Speaker A",
                start_seconds=0.0,
                end_seconds=120.0,
                segment_count=1,
            )
        ],
        timeline=[
            TimelineEntryPlan(
                timestamp_seconds=0.0,
                entry_type="scene",
                title="Scene 1",
                content="Training workshop",
                rank=0,
            )
        ],
    )
    await repo.save_analysis(record, analysis)
    loaded = await repo.get_by_asset_for_owner(asset.id, test_user.id)
    assert loaded is not None
    assert loaded.status == "completed"
    assert len(loaded.scenes) == 1
    assert len(loaded.highlights) == 1
    assert len(loaded.timeline_entries) == 1
