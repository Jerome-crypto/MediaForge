"""Shared API dependencies."""
from __future__ import annotations

import uuid
from collections.abc import AsyncIterator
from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import decode_token
from app.db.session import session_dep
from app.models.user import User
from app.repositories.asset import AssetRepository
from app.repositories.content_intelligence import ContentIntelligenceRepository
from app.repositories.generated_content import GeneratedContentRepository
from app.repositories.knowledge import KnowledgeRepository
from app.repositories.podcast import PodcastRepository
from app.repositories.project import ProjectRepository
from app.repositories.story import StoryRepository
from app.repositories.transcript import TranscriptRepository
from app.repositories.user import UserRepository
from app.repositories.video import VideoProjectRepository
from app.repositories.voice import NarrationRepository, VoiceRepository
from app.services.asset import AssetService
from app.services.auth import AuthService
from app.services.content_intelligence import ContentIntelligenceService
from app.services.generated_content import GeneratedContentService
from app.services.knowledge import KnowledgeService
from app.services.narration import NarrationService
from app.services.podcast import PodcastService
from app.services.project import ProjectService
from app.services.story import StoryService
from app.services.transcript import TranscriptService
from app.services.user import UserService
from app.services.video import VideoProjectService
from app.repositories.media_intelligence import MediaIntelligenceRepository
from app.services.media_intelligence import MediaIntelligenceService
from app.repositories.social import SocialRepository
from app.services.social import SocialService
from app.repositories.video_edit import VideoEditRepository
from app.services.video_edit_service import VideoEditService

_bearer = HTTPBearer(auto_error=False)


async def get_db_session() -> AsyncIterator[AsyncSession]:
    async for session in session_dep():
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


def get_user_repository(
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> UserRepository:
    return UserRepository(session)


def get_project_repository(
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> ProjectRepository:
    return ProjectRepository(session)


def get_asset_repository(
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> AssetRepository:
    return AssetRepository(session)



def get_auth_service(
    user_repo: Annotated[UserRepository, Depends(get_user_repository)],
) -> AuthService:
    return AuthService(user_repo)


def get_user_service(
    user_repo: Annotated[UserRepository, Depends(get_user_repository)],
) -> UserService:
    return UserService(user_repo)


def get_project_service(
    project_repo: Annotated[ProjectRepository, Depends(get_project_repository)],
) -> ProjectService:
    return ProjectService(project_repo)


def get_asset_service(
    asset_repo: Annotated[AssetRepository, Depends(get_asset_repository)],
    project_repo: Annotated[ProjectRepository, Depends(get_project_repository)],
) -> AssetService:
    return AssetService(asset_repo, project_repo)


def get_transcript_repository(
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> TranscriptRepository:
    return TranscriptRepository(session)


def get_content_intelligence_repository(
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> ContentIntelligenceRepository:
    return ContentIntelligenceRepository(session)


def get_transcript_service(
    transcript_repo: Annotated[TranscriptRepository, Depends(get_transcript_repository)],
) -> TranscriptService:
    return TranscriptService(transcript_repo)


def get_content_intelligence_service(
    intelligence_repo: Annotated[
        ContentIntelligenceRepository, Depends(get_content_intelligence_repository)
    ],
) -> ContentIntelligenceService:
    return ContentIntelligenceService(intelligence_repo)


def get_knowledge_repository(
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> KnowledgeRepository:
    return KnowledgeRepository(session)


def get_knowledge_service(
    knowledge_repo: Annotated[KnowledgeRepository, Depends(get_knowledge_repository)],
    transcript_repo: Annotated[TranscriptRepository, Depends(get_transcript_repository)],
) -> KnowledgeService:
    return KnowledgeService(knowledge_repo, transcript_repo)


def get_generated_content_repository(
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> GeneratedContentRepository:
    return GeneratedContentRepository(session)


def get_generated_content_service(
    content_repo: Annotated[GeneratedContentRepository, Depends(get_generated_content_repository)],
    knowledge_repo: Annotated[KnowledgeRepository, Depends(get_knowledge_repository)],
    transcript_repo: Annotated[TranscriptRepository, Depends(get_transcript_repository)],
) -> GeneratedContentService:
    return GeneratedContentService(content_repo, knowledge_repo, transcript_repo)


def get_story_repository(
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> StoryRepository:
    return StoryRepository(session)


def get_story_service(
    story_repo: Annotated[StoryRepository, Depends(get_story_repository)],
    knowledge_repo: Annotated[KnowledgeRepository, Depends(get_knowledge_repository)],
    transcript_repo: Annotated[TranscriptRepository, Depends(get_transcript_repository)],
) -> StoryService:
    return StoryService(story_repo, knowledge_repo, transcript_repo)


def get_podcast_repository(
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> PodcastRepository:
    return PodcastRepository(session)


def get_podcast_service(
    podcast_repo: Annotated[PodcastRepository, Depends(get_podcast_repository)],
    knowledge_repo: Annotated[KnowledgeRepository, Depends(get_knowledge_repository)],
    transcript_repo: Annotated[TranscriptRepository, Depends(get_transcript_repository)],
    story_repo: Annotated[StoryRepository, Depends(get_story_repository)],
) -> PodcastService:
    return PodcastService(podcast_repo, knowledge_repo, transcript_repo, story_repo)


def get_podcast_audio_service(
    podcast_repo: Annotated[PodcastRepository, Depends(get_podcast_repository)],
) -> "PodcastAudioService":
    from app.services.podcast_audio_service import PodcastAudioService
    return PodcastAudioService(podcast_repo)


def get_thumbnail_service() -> "ThumbnailService":
    from app.services.thumbnail_service import ThumbnailService
    return ThumbnailService()


def get_translation_service(
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> "TranslationService":
    from app.services.translation_service import TranslationService
    return TranslationService(session)


def get_brand_service(
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> "BrandService":
    from app.services.brand_service import BrandService
    return BrandService(session)


def get_voice_repository(
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> VoiceRepository:
    return VoiceRepository(session)


def get_narration_repository(
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> NarrationRepository:
    return NarrationRepository(session)


def get_narration_service(
    voice_repo: Annotated[VoiceRepository, Depends(get_voice_repository)],
    narration_repo: Annotated[NarrationRepository, Depends(get_narration_repository)],
    project_repo: Annotated[ProjectRepository, Depends(get_project_repository)],
    story_repo: Annotated[StoryRepository, Depends(get_story_repository)],
    podcast_repo: Annotated[PodcastRepository, Depends(get_podcast_repository)],
    content_repo: Annotated[GeneratedContentRepository, Depends(get_generated_content_repository)],
) -> NarrationService:
    return NarrationService(
        voice_repo,
        narration_repo,
        project_repo,
        story_repo,
        podcast_repo,
        content_repo,
    )


def get_video_repository(
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> VideoProjectRepository:
    return VideoProjectRepository(session)


def get_video_service(
    video_repo: Annotated[VideoProjectRepository, Depends(get_video_repository)],
    project_repo: Annotated[ProjectRepository, Depends(get_project_repository)],
    story_repo: Annotated[StoryRepository, Depends(get_story_repository)],
    narration_repo: Annotated[NarrationRepository, Depends(get_narration_repository)],
    asset_repo: Annotated[AssetRepository, Depends(get_asset_repository)],
) -> VideoProjectService:
    return VideoProjectService(video_repo, project_repo, story_repo, narration_repo, asset_repo)


def get_social_repository(
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> SocialRepository:
    return SocialRepository(session)


def get_social_service(
    social_repo: Annotated[SocialRepository, Depends(get_social_repository)],
    project_repo: Annotated[ProjectRepository, Depends(get_project_repository)],
) -> SocialService:
    return SocialService(social_repo, project_repo)


def get_media_intelligence_repository(
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> MediaIntelligenceRepository:
    return MediaIntelligenceRepository(session)


def get_media_intelligence_service(
    media_repo: Annotated[MediaIntelligenceRepository, Depends(get_media_intelligence_repository)],
    asset_repo: Annotated[AssetRepository, Depends(get_asset_repository)],
    transcript_repo: Annotated[TranscriptRepository, Depends(get_transcript_repository)],
    knowledge_repo: Annotated[KnowledgeRepository, Depends(get_knowledge_repository)],
) -> MediaIntelligenceService:
    return MediaIntelligenceService(media_repo, asset_repo, transcript_repo, knowledge_repo)


async def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> User:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "unauthorized", "message": "missing or invalid authorization"},
        )
    try:
        payload = decode_token(credentials.credentials, expected_type="access")
        user_id = uuid.UUID(payload["sub"])
    except (ValueError, KeyError) as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "unauthorized", "message": "invalid token"},
        ) from exc

    # Reject tokens that have been explicitly revoked (post-logout blacklist)
    from app.core.token_blacklist import is_blacklisted
    jti = payload.get("jti", "")
    if jti and is_blacklisted(jti):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "token_revoked", "message": "token has been revoked"},
        )

    user = await UserRepository(session).get_by_id(user_id)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "unauthorized", "message": "user not found"},
        )
    return user


def get_video_edit_repository(
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> VideoEditRepository:
    return VideoEditRepository(session)


def get_video_edit_service(
    edit_repo: Annotated[VideoEditRepository, Depends(get_video_edit_repository)],
    asset_repo: Annotated[AssetRepository, Depends(get_asset_repository)],
) -> VideoEditService:
    return VideoEditService(edit_repo, asset_repo)
