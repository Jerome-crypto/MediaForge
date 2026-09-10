import pytest
import uuid
from unittest.mock import AsyncMock, MagicMock, patch

from app.schemas.story import GenerateStoryRequest
from app.schemas.video import GenerateVideoRequest
from app.services.generated_content import GeneratedContentService
from app.services.story import StoryService
from app.services.video import VideoProjectService


@pytest.mark.asyncio
async def test_generate_content_project_fallback():
    """Verify GeneratedContentService can generate content without requiring a knowledge record."""
    mock_content_repo = MagicMock()
    mock_knowledge_repo = MagicMock()
    mock_transcript_repo = MagicMock()

    mock_pending = MagicMock()
    mock_pending.id = uuid.uuid4()
    mock_pending.content_type = "social"
    mock_pending.status = "completed"
    mock_pending.full_content = "Clean water transformed 500 households."

    mock_saved = MagicMock()
    mock_saved.id = mock_pending.id
    mock_saved.versions = [MagicMock(content="Clean water transformed 500 households.")]

    mock_content_repo.create_pending = AsyncMock(return_value=mock_pending)
    mock_content_repo.update = AsyncMock()
    mock_content_repo.save_generation = AsyncMock(return_value=mock_saved)
    mock_content_repo.get_by_id_for_owner = AsyncMock(return_value=mock_pending)

    service = GeneratedContentService(
        content_repo=mock_content_repo,
        knowledge_repo=mock_knowledge_repo,
        transcript_repo=mock_transcript_repo,
    )

    user_id = uuid.uuid4()
    project_id = uuid.uuid4()

    mock_project = MagicMock(id=project_id, title="Clean Water Project", description="Providing wells to communities")

    with patch("app.repositories.project.ProjectRepository") as MockProjRepo, \
         patch("app.ai.providers.get_llm_provider") as MockLLM:
        MockProjRepo.return_value.get_by_id_for_owner = AsyncMock(return_value=mock_project)
        MockLLM.return_value.generate = AsyncMock(return_value="Mocked AI Output")

        saved = await service.generate_from_project_context(
            owner_id=user_id,
            project_id=project_id,
            content_type="social",
            tone="professional",
            prompt_override="Goal: Clean drinking water | Target Audience: Donors",
        )

        assert saved is not None
        assert mock_content_repo.create_pending.awaited
        assert mock_content_repo.save_generation.awaited


@pytest.mark.asyncio
async def test_story_generation_without_knowledge_record():
    """Verify StoryService generates a story directly from prompt/project context."""
    mock_story_repo = MagicMock()
    mock_knowledge_repo = MagicMock()
    mock_transcript_repo = MagicMock()

    story_mock = MagicMock(
        id=uuid.uuid4(),
        project_id=uuid.uuid4(),
        knowledge_record_id=None,
        story_type="impact_story",
        audience="community_members",
        framework_type="challenge_action_impact",
        status="completed",
        progress_percent=100,
        error_message=None,
        arc_beginning="Beginning",
        arc_conflict="Conflict",
        arc_challenge="Challenge",
        arc_action="Action",
        arc_result="Result",
        arc_future_direction="Future",
        versions=[],
        quotes=[],
        scores=[],
    )
    mock_story_repo.create_pending = AsyncMock(return_value=story_mock)
    mock_story_repo.save_generation = AsyncMock(return_value=story_mock)
    mock_story_repo.get_by_id_for_owner = AsyncMock(return_value=story_mock)

    service = StoryService(
        story_repo=mock_story_repo,
        knowledge_repo=mock_knowledge_repo,
        transcript_repo=mock_transcript_repo,
    )

    user_id = uuid.uuid4()
    project_id = uuid.uuid4()

    req = GenerateStoryRequest(
        project_id=project_id,
        prompt="A documentary on urban reforestation",
        story_types=["linear"],
        audience="general",
    )

    with patch("app.repositories.project.ProjectRepository") as MockProjRepo, \
         patch("app.ai.providers.get_llm_provider") as MockLLM:
        MockProjRepo.return_value.get_by_id_for_owner = AsyncMock(return_value=MagicMock(id=project_id, title="Reforest Urban", description="Green spaces"))
        MockLLM.return_value.generate = AsyncMock(return_value="Mocked Story Generation")

        res = await service.generate(owner_id=user_id, payload=req)
        assert res.items is not None
        mock_story_repo.create_pending.assert_awaited_once()
        assert mock_story_repo.create_pending.call_args[1].get("knowledge_record_id") is None


def test_video_template_and_ratio_normalization():
    """Verify VideoProjectService normalizes templates like 'documentary' and aspect ratios like '16:9'."""
    service = VideoProjectService(
        video_repo=MagicMock(),
        project_repo=MagicMock(),
        story_repo=MagicMock(),
        narration_repo=MagicMock(),
        asset_repo=MagicMock(),
    )

    # Template normalization maps aliases
    assert service._normalize_template("documentary") == "project_showcase"
    assert service._normalize_template("project_showcase") == "project_showcase"
    assert service._normalize_template("community") == "community_story"
    assert service._normalize_template("unknown_xyz") == "project_showcase"

    # Aspect ratio normalization converts colons to underscores and preserves validity
    assert service._normalize_aspect_ratios(["16:9"]) == ["16_9"]
    assert service._normalize_aspect_ratios(["9:16", "1:1"]) == ["9_16", "1_1"]
    assert service._normalize_aspect_ratios(["16_9"]) == ["16_9"]

    # Resolution normalization
    assert service._normalize_resolution("1080p") == "1080p"
    assert service._normalize_resolution("unknown") == "1080p"

    # Schema acceptance
    req = GenerateVideoRequest(
        project_id=uuid.uuid4(),
        story_id=uuid.uuid4(),
        template_type="project_showcase",
        aspect_ratios=["16_9"],
    )
    assert req.template_type == "project_showcase"
    assert req.aspect_ratios == ["16_9"]
