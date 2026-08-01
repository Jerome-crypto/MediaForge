"""Additional narration service and provider tests."""
from __future__ import annotations

import uuid
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.ai.voice.context import extract_podcast_script_text, extract_generated_content_text
from app.ai.voice.providers import get_voice_provider
from app.core.errors import NotFoundError, ValidationError
from app.models.generated_content import GeneratedContent, ContentVersion
from app.models.podcast import Podcast, PodcastScript
from app.models.voice import Voice
from app.services.narration import NarrationService


def test_get_voice_provider_invalid():
    with pytest.raises(ValidationError):
        get_voice_provider("cloud_api")


def test_get_voice_provider_kokoro():
    assert get_voice_provider("kokoro").engine_name == "kokoro"


def test_get_voice_provider_piper():
    assert get_voice_provider("piper").engine_name == "piper"


def test_extract_podcast_script_text_prefers_full_script():
    podcast = Podcast(
        project_id=uuid.uuid4(),
        knowledge_record_id=uuid.uuid4(),
        podcast_format="interview_podcast",
        audience="donors",
        template_type="ngo_podcast",
        status="completed",
        progress_percent=100,
    )
    podcast.__dict__["scripts"] = [
        PodcastScript(podcast_id=podcast.id, script_type="host_guide", content="Guide"),
        PodcastScript(podcast_id=podcast.id, script_type="full_script", content="Full episode script"),
    ]
    assert extract_podcast_script_text(podcast) == "Full episode script"


def test_extract_generated_content_text():
    content = GeneratedContent(
        project_id=uuid.uuid4(),
        knowledge_record_id=uuid.uuid4(),
        content_type="blog_article",
        tone="professional",
        status="completed",
        progress_percent=100,
    )
    content.__dict__["versions"] = [
        ContentVersion(generated_content_id=content.id, version="long", content="Blog article body"),
    ]
    assert extract_generated_content_text(content) == "Blog article body"


@pytest.mark.asyncio
async def test_narration_service_get_voice_not_found():
    voice_repo = AsyncMock()
    voice_repo.get_by_id = AsyncMock(return_value=None)
    service = NarrationService(
        voice_repo,
        AsyncMock(),
        AsyncMock(),
        AsyncMock(),
        AsyncMock(),
        AsyncMock(),
    )
    with pytest.raises(NotFoundError):
        await service.get_voice(uuid.uuid4())


@pytest.mark.asyncio
async def test_narration_service_delete():
    record = MagicMock()
    narration_repo = AsyncMock()
    narration_repo.get_by_id_for_owner = AsyncMock(return_value=record)
    narration_repo.delete = AsyncMock()
    service = NarrationService(
        AsyncMock(),
        narration_repo,
        AsyncMock(),
        AsyncMock(),
        AsyncMock(),
        AsyncMock(),
    )
    await service.delete(uuid.uuid4(), uuid.uuid4())
    narration_repo.delete.assert_awaited_once_with(record)


@pytest.mark.asyncio
async def test_preview_voice_uses_existing_sample():
    voice = Voice(
        id=uuid.uuid4(),
        name="Narrator",
        language="en",
        gender="male",
        description="Test",
        engine="kokoro",
        engine_voice_id="am_adam",
        profile_type="professional_narrator",
        status="active",
        sample_path="voices/sample.wav",
    )
    voice_repo = AsyncMock()
    voice_repo.get_by_id = AsyncMock(return_value=voice)
    service = NarrationService(
        voice_repo,
        AsyncMock(),
        AsyncMock(),
        AsyncMock(),
        AsyncMock(),
        AsyncMock(),
    )
    with patch("app.services.narration.signed_url", return_value="https://minio.test/sample"):
        result = await service.preview_voice(voice.id)
    assert result.preview_url == "https://minio.test/sample"


@pytest.mark.asyncio
async def test_list_voices_and_list_for_project():
    voice = Voice(
        id=uuid.uuid4(),
        name="Narrator",
        language="en",
        gender="male",
        description="Test",
        engine="kokoro",
        engine_voice_id="am_adam",
        profile_type="professional_narrator",
        status="active",
    )
    voice_repo = AsyncMock()
    voice_repo.list_active = AsyncMock(return_value=[voice])
    narration_repo = AsyncMock()
    record = MagicMock()
    record.id = uuid.uuid4()
    record.project_id = uuid.uuid4()
    record.voice_id = voice.id
    record.source_type = "custom_text"
    record.narration_style = "normal"
    record.source_text = "Text"
    record.story_id = None
    record.podcast_id = None
    record.generated_content_id = None
    record.status = "completed"
    record.progress_percent = 100
    record.error_message = None
    record.__dict__["voice"] = voice
    record.__dict__["audio_assets"] = []
    record.__dict__["jobs"] = []
    narration_repo.list_for_project = AsyncMock(return_value=[record])
    service = NarrationService(
        voice_repo,
        narration_repo,
        AsyncMock(),
        AsyncMock(),
        AsyncMock(),
        AsyncMock(),
    )
    with patch("app.services.narration.signed_url", return_value="https://minio.test/signed"):
        voices = await service.list_voices()
        listed = await service.list_for_project(uuid.uuid4(), record.project_id)
    assert voices.total == 1
    assert listed.total == 1
