"""Unit tests for SocialService and Social API models."""
from __future__ import annotations

import uuid
import pytest
from unittest.mock import AsyncMock, MagicMock

from app.core.errors import NotFoundError, ValidationError
from app.models.social_account import AccountStatus, PublicationStatus, SocialAccount, SocialPublication
from app.schemas.social import ConnectAccountRequest, PublishPostRequest
from app.services.social import SocialService


@pytest.mark.asyncio
async def test_connect_account_success() -> None:
    social_repo = AsyncMock()
    project_repo = AsyncMock()
    service = SocialService(social_repo, project_repo)

    user_id = uuid.uuid4()
    mock_account = SocialAccount(
        id=uuid.uuid4(),
        user_id=user_id,
        platform="linkedin",
        account_name="LinkedIn Account (@hope_org)",
        handle="@hope_org",
        status=AccountStatus.CONNECTED.value,
    )
    social_repo.create_account.return_value = mock_account

    req = ConnectAccountRequest(platform="linkedin", handle="hope_org")
    res = await service.connect_account(user_id, req)

    assert res.platform == "linkedin"
    assert res.handle == "@hope_org"
    assert res.status == "connected"
    social_repo.create_account.assert_called_once()


@pytest.mark.asyncio
async def test_connect_account_unsupported_platform() -> None:
    social_repo = AsyncMock()
    project_repo = AsyncMock()
    service = SocialService(social_repo, project_repo)

    user_id = uuid.uuid4()
    req = ConnectAccountRequest(platform="myspace", handle="hope_org")

    with pytest.raises(ValidationError) as excinfo:
        await service.connect_account(user_id, req)

    assert "unsupported platform" in str(excinfo.value)


@pytest.mark.asyncio
async def test_publish_post_success() -> None:
    social_repo = AsyncMock()
    project_repo = AsyncMock()
    service = SocialService(social_repo, project_repo)

    user_id = uuid.uuid4()
    project_id = uuid.uuid4()
    account_id = uuid.uuid4()

    mock_project = MagicMock(id=project_id, owner_id=user_id)
    project_repo.get_by_id_for_owner.return_value = mock_project

    mock_account = SocialAccount(
        id=account_id,
        user_id=user_id,
        platform="twitter",
        account_name="X Account (@hope_org)",
        handle="@hope_org",
        status=AccountStatus.CONNECTED.value,
    )
    social_repo.get_by_id.return_value = mock_account

    mock_pub = SocialPublication(
        id=uuid.uuid4(),
        project_id=project_id,
        content_id=None,
        social_account_id=account_id,
        platform="twitter",
        post_text="Test automated post content",
        post_url="https://x.com/hope_org/status/123456",
        status=PublicationStatus.PUBLISHED.value,
    )
    social_repo.create_publication.return_value = mock_pub
    social_repo.get_publication_by_id.return_value = mock_pub

    req = PublishPostRequest(
        project_id=project_id,
        account_ids=[account_id],
        post_text="Test automated post content",
    )

    res = await service.publish_post(user_id, req)
    assert res.total_published == 1
    assert res.publications[0].platform == "twitter"
    assert "x.com" in res.publications[0].post_url
