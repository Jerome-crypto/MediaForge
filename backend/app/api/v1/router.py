"""API v1 router aggregation."""
from __future__ import annotations

from fastapi import APIRouter

from app.api.v1 import (
    assets,
    auth,
    brands,
    content,
    intelligence,
    knowledge,
    media,
    narration,
    notifications,
    podcasts,
    projects,
    stories,
    transcripts,
    videos,
    voices,
    settings,
    social,
    storage,
    templates,
)

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(auth.router)
api_router.include_router(brands.router)
api_router.include_router(projects.router)
api_router.include_router(assets.router)
api_router.include_router(transcripts.router)
api_router.include_router(intelligence.router)
api_router.include_router(knowledge.router)
api_router.include_router(media.router)
api_router.include_router(content.router)
api_router.include_router(stories.router)
api_router.include_router(podcasts.router)
api_router.include_router(voices.router)
api_router.include_router(narration.router)
api_router.include_router(videos.router)
api_router.include_router(settings.router)
api_router.include_router(social.router)
api_router.include_router(templates.router)
api_router.include_router(notifications.router)
api_router.include_router(storage.router)
