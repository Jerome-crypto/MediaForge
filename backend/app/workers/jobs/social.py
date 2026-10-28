"""Social media background publication jobs."""
from __future__ import annotations

import dramatiq


def enqueue_social_publication(publication_id: str) -> None:
    social_publication_job.send(publication_id)


@dramatiq.actor(actor_name="social_publication_job", max_retries=3, min_backoff=2000, max_backoff=30000)
def social_publication_job(publication_id: str) -> None:
    """Execute background social publication dispatch."""
    import asyncio
    from app.db.session import get_session_factory
    from app.repositories.social import SocialRepository
    from app.services.social import SocialService

    async def _process():
        session_factory = get_session_factory()
        async with session_factory() as session:
            from app.repositories.project import ProjectRepository
            social_repo = SocialRepository(session)
            project_repo = ProjectRepository(session)
            service = SocialService(social_repo, project_repo)
            await service.process_publication(publication_id)

    asyncio.run(_process())
