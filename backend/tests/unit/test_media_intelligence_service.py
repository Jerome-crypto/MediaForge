"""Unit tests for media intelligence service helpers."""
from __future__ import annotations

import uuid
from unittest.mock import AsyncMock

import pytest

from app.models.media_intelligence import MediaIntelligenceRecord, MediaIntelligenceStatus
from app.core.errors import NotFoundError
from app.services.media_intelligence import MediaIntelligenceService


@pytest.mark.asyncio
async def test_media_intelligence_service_record_not_found():
    service = MediaIntelligenceService(
        media_repo=AsyncMock(get_by_asset_for_owner=AsyncMock(return_value=None)),
        asset_repo=AsyncMock(get_by_id_for_owner=AsyncMock(return_value=object())),
        transcript_repo=AsyncMock(),
        knowledge_repo=AsyncMock(),
    )
    with pytest.raises(NotFoundError):
        await service.get_timeline(uuid.uuid4(), uuid.uuid4())
