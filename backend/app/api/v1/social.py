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
    import httpx
    from app.core.config import get_settings
    settings = get_settings()

    platform = payload.platform.lower().strip()
    code = payload.code.strip()
    handle = payload.handle or f"@{platform}_user"
    account_name = f"{platform.title()} Account"
    avatar_url: str | None = None
    access_token: str | None = None

    redirect_uri = f"{settings.client_url}/social-callback?platform={platform}"

    try:
        if platform == "linkedin" and settings.linkedin_client_id and settings.linkedin_client_secret:
            async with httpx.AsyncClient(timeout=20) as client:
                token_resp = await client.post(
                    "https://www.linkedin.com/oauth/v2/accessToken",
                    data={
                        "grant_type": "authorization_code",
                        "code": code,
                        "redirect_uri": redirect_uri,
                        "client_id": settings.linkedin_client_id,
                        "client_secret": settings.linkedin_client_secret,
                    },
                    headers={"Content-Type": "application/x-www-form-urlencoded"},
                )
                if token_resp.status_code == 200:
                    tok_data = token_resp.json()
                    access_token = tok_data.get("access_token")
                    if access_token:
                        # Fetch LinkedIn user profile
                        p_resp = await client.get(
                            "https://api.linkedin.com/v2/userinfo",
                            headers={"Authorization": f"Bearer {access_token}"},
                        )
                        if p_resp.status_code == 200:
                            p_data = p_resp.json()
                            account_name = p_data.get("name") or account_name
                            handle = f"@{p_data.get('sub', 'linkedin_user')}"
                            avatar_url = p_data.get("picture")

        elif platform == "twitter" and settings.twitter_client_id and settings.twitter_client_secret:
            async with httpx.AsyncClient(timeout=20) as client:
                token_resp = await client.post(
                    "https://api.twitter.com/2/oauth2/token",
                    data={
                        "grant_type": "authorization_code",
                        "code": code,
                        "redirect_uri": redirect_uri,
                        "code_verifier": "challenge",
                        "client_id": settings.twitter_client_id,
                    },
                    auth=(settings.twitter_client_id, settings.twitter_client_secret),
                    headers={"Content-Type": "application/x-www-form-urlencoded"},
                )
                if token_resp.status_code == 200:
                    tok_data = token_resp.json()
                    access_token = tok_data.get("access_token")
                    if access_token:
                        u_resp = await client.get(
                            "https://api.twitter.com/2/users/me?user.fields=profile_image_url,name,username",
                            headers={"Authorization": f"Bearer {access_token}"},
                        )
                        if u_resp.status_code == 200:
                            u_data = u_resp.json().get("data", {})
                            account_name = u_data.get("name") or account_name
                            handle = f"@{u_data.get('username', 'twitter_user')}"
                            avatar_url = u_data.get("profile_image_url")

        elif platform == "facebook" and settings.facebook_app_id and settings.facebook_app_secret:
            async with httpx.AsyncClient(timeout=20) as client:
                token_resp = await client.get(
                    "https://graph.facebook.com/v19.0/oauth/access_token",
                    params={
                        "client_id": settings.facebook_app_id,
                        "client_secret": settings.facebook_app_secret,
                        "redirect_uri": redirect_uri,
                        "code": code,
                    },
                )
                if token_resp.status_code == 200:
                    tok_data = token_resp.json()
                    user_token = tok_data.get("access_token")
                    if user_token:
                        # Get user's managed Facebook Pages
                        pages_resp = await client.get(
                            "https://graph.facebook.com/v19.0/me/accounts",
                            params={"access_token": user_token},
                        )
                        if pages_resp.status_code == 200 and pages_resp.json().get("data"):
                            page = pages_resp.json()["data"][0]
                            access_token = page.get("access_token", user_token)
                            account_name = f"Facebook Page: {page.get('name')}"
                            handle = f"@{page.get('name', 'fb_page').lower().replace(' ', '_')}"
                        else:
                            access_token = user_token
                            handle = "@facebook_creator"

        elif platform == "instagram" and (settings.instagram_app_id or settings.facebook_app_id):
            app_id = settings.instagram_app_id or settings.facebook_app_id
            app_secret = settings.instagram_app_secret or settings.facebook_app_secret
            async with httpx.AsyncClient(timeout=20) as client:
                token_resp = await client.get(
                    "https://graph.facebook.com/v19.0/oauth/access_token",
                    params={
                        "client_id": app_id,
                        "client_secret": app_secret,
                        "redirect_uri": redirect_uri,
                        "code": code,
                    },
                )
                if token_resp.status_code == 200:
                    access_token = token_resp.json().get("access_token")
                    handle = "@instagram_creator"
                    account_name = "Instagram Business Account"

        elif platform == "youtube" and settings.google_client_id and settings.google_client_secret:
            async with httpx.AsyncClient(timeout=20) as client:
                token_resp = await client.post(
                    "https://oauth2.googleapis.com/token",
                    data={
                        "grant_type": "authorization_code",
                        "code": code,
                        "redirect_uri": redirect_uri,
                        "client_id": settings.google_client_id,
                        "client_secret": settings.google_client_secret,
                    },
                )
                if token_resp.status_code == 200:
                    tok_data = token_resp.json()
                    access_token = tok_data.get("access_token")
                    if access_token:
                        ch_resp = await client.get(
                            "https://www.googleapis.com/youtube/v3/channels?part=snippet&mine=true",
                            headers={"Authorization": f"Bearer {access_token}"},
                        )
                        if ch_resp.status_code == 200 and ch_resp.json().get("items"):
                            item = ch_resp.json()["items"][0]["snippet"]
                            account_name = item.get("title", "YouTube Channel")
                            handle = f"@{item.get('customUrl', item.get('title', 'youtube_creator')).lstrip('@')}"
                            avatar_url = item.get("thumbnails", {}).get("default", {}).get("url")

    except Exception as exc:
        import logging
        logging.getLogger("mediaforge.social.oauth").warning(f"OAuth code exchange exception: {exc}")

    return await service.connect_account(
        current_user.id,
        ConnectAccountRequest(
            platform=platform,
            handle=handle,
            account_name=account_name,
        ),
        access_token=access_token,
        avatar_url=avatar_url,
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
