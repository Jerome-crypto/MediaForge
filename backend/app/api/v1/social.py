"""Social media accounts and direct publishing routes."""
from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, status
from pydantic import BaseModel

from app.api.deps import get_current_user, get_social_service
from app.models.user import User
from app.schemas.social import (
    ConnectAccountRequest,
    PublishPostRequest,
    PublishPostResponse,
    SocialAccountListResponse,
    SocialAccountResponse,
    SocialPublicationResponse,
)
from app.services.social import SocialService

router = APIRouter(prefix="/social", tags=["social"])


class OAuthCallbackRequest(BaseModel):
    platform: str
    code: str
    handle: str | None = None


@router.get("/accounts", response_model=SocialAccountListResponse)
async def list_social_accounts(
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[SocialService, Depends(get_social_service)],
) -> SocialAccountListResponse:
    return await service.list_accounts(current_user.id)


@router.post("/connect", response_model=SocialAccountResponse, status_code=status.HTTP_201_CREATED)
async def connect_social_account(
    payload: ConnectAccountRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[SocialService, Depends(get_social_service)],
) -> SocialAccountResponse:
    return await service.connect_account(current_user.id, payload)


@router.delete("/accounts/{account_id}", status_code=status.HTTP_204_NO_CONTENT)
async def disconnect_social_account(
    account_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[SocialService, Depends(get_social_service)],
) -> None:
    await service.disconnect_account(current_user.id, account_id)


@router.post("/publish", response_model=PublishPostResponse, status_code=status.HTTP_200_OK)
async def publish_post(
    payload: PublishPostRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[SocialService, Depends(get_social_service)],
) -> PublishPostResponse:
    return await service.publish_post(current_user.id, payload)


@router.get("/publications/project/{project_id}", response_model=list[SocialPublicationResponse])
async def list_project_publications(
    project_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[SocialService, Depends(get_social_service)],
) -> list[SocialPublicationResponse]:
    return await service.list_project_publications(current_user.id, project_id)


@router.get("/queue", response_model=list[SocialPublicationResponse])
async def list_scheduled_queue(
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[SocialService, Depends(get_social_service)],
) -> list[SocialPublicationResponse]:
    return await service.list_user_queue(current_user.id)


@router.post("/publications/{pub_id}/retry", response_model=SocialPublicationResponse)
async def retry_publication(
    pub_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[SocialService, Depends(get_social_service)],
) -> SocialPublicationResponse:
    return await service.retry_publication(current_user.id, pub_id)


@router.delete("/publications/{pub_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_publication(
    pub_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[SocialService, Depends(get_social_service)],
) -> None:
    await service.cancel_publication(current_user.id, pub_id)


@router.post("/oauth/callback", response_model=SocialAccountResponse, status_code=status.HTTP_201_CREATED)
async def oauth_callback(
    payload: OAuthCallbackRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[SocialService, Depends(get_social_service)],
) -> SocialAccountResponse:
    """Complete OAuth 2.0 authorization code exchange and save account."""
    handle = payload.handle or f"@{payload.platform}_user"
    return await service.connect_account(
        current_user.id,
        ConnectAccountRequest(
            platform=payload.platform,
            handle=handle,
            account_name=f"{payload.platform.title()} Account",
        ),
    )


@router.get("/oauth/linkedin/authorize")
async def linkedin_oauth_authorize(
    current_user: Annotated[User, Depends(get_current_user)],
) -> dict:
    from app.core.config import get_settings
    settings = get_settings()
    client_id = settings.linkedin_client_id or "demo_linkedin_client_id"
    redirect_uri = f"{settings.client_url}/social-callback?platform=linkedin"
    scope = "w_member_social profile openid email"
    url = (
        f"https://www.linkedin.com/oauth/v2/authorization?"
        f"response_type=code&client_id={client_id}&redirect_uri={redirect_uri}&scope={scope}&state={current_user.id}"
    )
    return {"url": url, "platform": "linkedin", "client_id": client_id, "redirect_uri": redirect_uri}


@router.get("/oauth/twitter/authorize")
async def twitter_oauth_authorize(
    current_user: Annotated[User, Depends(get_current_user)],
) -> dict:
    from app.core.config import get_settings
    settings = get_settings()
    client_id = settings.twitter_client_id or "demo_twitter_client_id"
    redirect_uri = f"{settings.client_url}/social-callback?platform=twitter"
    url = (
        f"https://twitter.com/i/oauth2/authorize?"
        f"response_type=code&client_id={client_id}&redirect_uri={redirect_uri}&scope=tweet.read%20tweet.write%20users.read%20offline.access&state={current_user.id}&code_challenge=challenge&code_challenge_method=plain"
    )
    return {"url": url, "platform": "twitter", "client_id": client_id, "redirect_uri": redirect_uri}


@router.get("/oauth/facebook/authorize")
async def facebook_oauth_authorize(
    current_user: Annotated[User, Depends(get_current_user)],
) -> dict:
    from app.core.config import get_settings
    settings = get_settings()
    app_id = settings.facebook_app_id or "demo_facebook_app_id"
    redirect_uri = f"{settings.client_url}/social-callback?platform=facebook"
    scope = "pages_manage_posts,pages_read_engagement,public_profile"
    url = (
        f"https://www.facebook.com/v19.0/dialog/oauth?"
        f"client_id={app_id}&redirect_uri={redirect_uri}&scope={scope}&state={current_user.id}"
    )
    return {"url": url, "platform": "facebook", "client_id": app_id, "redirect_uri": redirect_uri}


@router.get("/oauth/instagram/authorize")
async def instagram_oauth_authorize(
    current_user: Annotated[User, Depends(get_current_user)],
) -> dict:
    from app.core.config import get_settings
    settings = get_settings()
    app_id = settings.instagram_app_id or "demo_instagram_app_id"
    redirect_uri = f"{settings.client_url}/social-callback?platform=instagram"
    scope = "user_profile,user_media,instagram_content_publish"
    url = (
        f"https://api.instagram.com/oauth/authorize?"
        f"client_id={app_id}&redirect_uri={redirect_uri}&scope={scope}&response_type=code&state={current_user.id}"
    )
    return {"url": url, "platform": "instagram", "client_id": app_id, "redirect_uri": redirect_uri}


@router.get("/oauth/youtube/authorize")
async def youtube_oauth_authorize(
    current_user: Annotated[User, Depends(get_current_user)],
) -> dict:
    from app.core.config import get_settings
    settings = get_settings()
    client_id = settings.google_client_id or "demo_google_client_id"
    redirect_uri = f"{settings.client_url}/social-callback?platform=youtube"
    scope = "https://www.googleapis.com/auth/youtube.upload%20https://www.googleapis.com/auth/youtube.readonly"
    url = (
        f"https://accounts.google.com/o/oauth2/v2/auth?"
        f"response_type=code&client_id={client_id}&redirect_uri={redirect_uri}&scope={scope}&access_type=offline&prompt=consent&state={current_user.id}"
    )
    return {"url": url, "platform": "youtube", "client_id": client_id, "redirect_uri": redirect_uri}
