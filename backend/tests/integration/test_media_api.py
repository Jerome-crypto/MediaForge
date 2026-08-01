"""Integration tests for media intelligence API."""
from __future__ import annotations

from httpx import AsyncClient

from app.models.asset import AssetType
from app.models.media_intelligence import (
    MediaActivity,
    MediaHighlight,
    MediaIntelligenceRecord,
    MediaIntelligenceStatus,
    MediaOCR,
    MediaScene,
    MediaTimelineEntry,
)
from app.repositories.asset import AssetRepository
from app.repositories.project import ProjectRepository


async def _seed_media_intelligence(db_session, test_user):
    project = await ProjectRepository(db_session).create(owner_id=test_user.id, title="Media API")
    asset = await AssetRepository(db_session).create(
        project_id=project.id,
        file_name="community_event.mp4",
        original_filename="community_event.mp4",
        file_type=AssetType.VIDEO,
        mime_type="video/mp4",
        storage_path=f"{project.id}/community_event.mp4",
        size=4096,
    )
    record = MediaIntelligenceRecord(
        asset_id=asset.id,
        project_id=project.id,
        duration_seconds=1800.0,
        status=MediaIntelligenceStatus.COMPLETED.value,
        progress_percent=100,
    )
    db_session.add(record)
    await db_session.flush()
    db_session.add(
        MediaScene(
            media_record_id=record.id,
            rank=1,
            start_seconds=0.0,
            end_seconds=600.0,
            duration_seconds=600.0,
            description="Opening session",
            visual_description="Community members in a training workshop.",
            face_count=12,
            emotion_label="engagement",
            emotion_confidence=0.7,
        )
    )
    db_session.add(
        MediaActivity(
            media_record_id=record.id,
            activity_type="training",
            start_seconds=0.0,
            end_seconds=1800.0,
            confidence=0.85,
            description="Skills training workshop",
        )
    )
    db_session.add(
        MediaHighlight(
            media_record_id=record.id,
            start_seconds=0.0,
            end_seconds=600.0,
            title="Opening session",
            reason="high engagement",
            confidence=0.8,
        )
    )
    db_session.add(
        MediaOCR(
            media_record_id=record.id,
            detected_text="Women Entrepreneurship Training",
            timestamp_seconds=120.0,
            confidence=0.75,
        )
    )
    db_session.add(
        MediaTimelineEntry(
            media_record_id=record.id,
            timestamp_seconds=0.0,
            entry_type="scene",
            title="Opening session",
            content="Community members in a training workshop.",
            rank=0,
        )
    )
    await db_session.flush()
    return project, asset, record


async def test_media_timeline_scenes_highlights_ocr_and_search(
    client: AsyncClient, db_session, auth_headers, test_user
):
    _project, asset, _record = await _seed_media_intelligence(db_session, test_user)

    timeline = await client.get(f"/api/v1/media/{asset.id}/timeline", headers=auth_headers)
    assert timeline.status_code == 200
    assert timeline.json()["entries"]

    scenes = await client.get(f"/api/v1/media/{asset.id}/scenes", headers=auth_headers)
    assert scenes.status_code == 200
    assert scenes.json()["total"] == 1

    highlights = await client.get(f"/api/v1/media/{asset.id}/highlights", headers=auth_headers)
    assert highlights.status_code == 200
    assert highlights.json()["total"] == 1

    ocr = await client.get(f"/api/v1/media/{asset.id}/ocr", headers=auth_headers)
    assert ocr.status_code == 200
    assert "Entrepreneurship" in ocr.json()["items"][0]["detected_text"]

    search = await client.get(
        f"/api/v1/media/{asset.id}/search",
        headers=auth_headers,
        params={"q": "training workshop"},
    )
    assert search.status_code == 200
    assert search.json()["total"] >= 1
