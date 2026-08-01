"""Knowledge layer background jobs."""
from __future__ import annotations

import dramatiq

from app.services.knowledge_runner import KnowledgeRunner

_runner = KnowledgeRunner()


@dramatiq.actor(max_retries=3, min_backoff=2000, max_backoff=30000)
def knowledge_generation_job(transcript_id: str) -> None:
    _runner.run_full_generation(transcript_id)


@dramatiq.actor(max_retries=3, min_backoff=2000, max_backoff=30000)
def summary_generation_job(knowledge_id: str) -> None:
    _runner.run_regeneration(knowledge_id, ["summary"])


@dramatiq.actor(max_retries=3, min_backoff=2000, max_backoff=30000)
def classification_generation_job(knowledge_id: str) -> None:
    _runner.run_regeneration(knowledge_id, ["classification"])


@dramatiq.actor(max_retries=3, min_backoff=2000, max_backoff=30000)
def entity_generation_job(knowledge_id: str) -> None:
    _runner.run_regeneration(knowledge_id, ["entities"])
