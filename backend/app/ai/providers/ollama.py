"""Ollama LLM provider with retry, timeout, and health checks."""
from __future__ import annotations

import asyncio
import time
from typing import Any

import httpx

from app.core.config import Settings, get_settings
from app.core.logging import get_logger

log = get_logger("mediaforge.ai.ollama")


class OllamaProvider:
    def __init__(
        self,
        settings: Settings | None = None,
        *,
        max_retries: int = 3,
        retry_backoff_s: float = 1.0,
    ) -> None:
        self._settings = settings or get_settings()
        self._max_retries = max_retries
        self._retry_backoff_s = retry_backoff_s

    @property
    def _base_url(self) -> str:
        return self._settings.ollama_base_url.rstrip("/")

    @property
    def _model(self) -> str:
        return self._settings.ollama_default_model

    async def generate(
        self,
        prompt: str,
        *,
        system_prompt: str | None = None,
        json_mode: bool = False,
    ) -> str:
        return await asyncio.to_thread(
            self.generate_sync,
            prompt,
            system_prompt=system_prompt,
            json_mode=json_mode,
        )

    def generate_sync(
        self,
        prompt: str,
        *,
        system_prompt: str | None = None,
        json_mode: bool = False,
    ) -> str:
        payload: dict[str, Any] = {
            "model": self._model,
            "prompt": prompt,
            "stream": False,
        }
        if system_prompt:
            payload["system"] = system_prompt
        if json_mode:
            payload["format"] = "json"

        url = f"{self._base_url}/api/generate"
        last_error: Exception | None = None

        for attempt in range(1, self._max_retries + 1):
            try:
                with httpx.Client(timeout=self._settings.ollama_timeout_s) as client:
                    response = client.post(url, json=payload)
                    response.raise_for_status()
                    result = response.json().get("response", "")
                    log.info(
                        "ollama.generate.success",
                        model=self._model,
                        attempt=attempt,
                        chars=len(result),
                    )
                    return result
            except (httpx.TimeoutException, httpx.HTTPError) as exc:
                last_error = exc
                log.warning(
                    "ollama.generate.retry",
                    model=self._model,
                    attempt=attempt,
                    error=str(exc),
                )
                if attempt < self._max_retries:
                    time.sleep(self._retry_backoff_s * attempt)

        assert last_error is not None
        log.error("ollama.generate.failed", model=self._model, error=str(last_error))
        raise last_error

    async def health_check(self) -> bool:
        return await asyncio.to_thread(self._health_check_sync)

    def _health_check_sync(self) -> bool:
        try:
            with httpx.Client(timeout=10) as client:
                response = client.get(f"{self._base_url}/api/tags")
                return response.status_code == 200
        except httpx.HTTPError:
            return False


def get_llm_provider():
    from app.ai.providers import get_llm_provider as _get_llm_provider
    return _get_llm_provider()

