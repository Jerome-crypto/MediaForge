"""OpenAI-compatible LLM provider for Groq, Hugging Face, OpenRouter, DeepInfra, etc."""
from __future__ import annotations

import asyncio
import time
from typing import Any

import httpx

from app.core.config import Settings, get_settings
from app.core.logging import get_logger

log = get_logger("mediaforge.ai.openai_compatible")


class OpenAICompatibleProvider:
    """Universal LLM Provider for cloud-hosted open-source models using OpenAI chat completion format."""

    def __init__(
        self,
        settings: Settings | None = None,
        *,
        api_key: str | None = None,
        base_url: str | None = None,
        model: str | None = None,
        max_retries: int = 3,
        retry_backoff_s: float = 1.0,
    ) -> None:
        self._settings = settings or get_settings()
        
        provider_type = self._settings.llm_provider_type.lower()
        
        if api_key:
            self._api_key = api_key
        elif provider_type in ("grok", "xai") and self._settings.grok_api_key:
            self._api_key = self._settings.grok_api_key
        elif provider_type == "groq" and self._settings.groq_api_key:
            self._api_key = self._settings.groq_api_key
        elif provider_type == "openai" and self._settings.openai_api_key:
            self._api_key = self._settings.openai_api_key
        else:
            self._api_key = self._settings.llm_api_key

        if base_url:
            self._base_url = base_url.rstrip("/")
        elif provider_type in ("grok", "xai"):
            self._base_url = "https://api.x.ai/v1"
        elif provider_type == "groq":
            self._base_url = "https://api.groq.com/openai/v1"
        elif provider_type == "openai":
            self._base_url = "https://api.openai.com/v1"
        elif provider_type == "huggingface":
            self._base_url = "https://api-inference.huggingface.co/v1"
        else:
            self._base_url = self._settings.llm_base_url.rstrip("/")

        self._model = model or self._settings.llm_model
        self._max_retries = max_retries
        self._retry_backoff_s = retry_backoff_s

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
        messages: list[dict[str, str]] = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        payload: dict[str, Any] = {
            "model": self._model,
            "messages": messages,
            "temperature": 0.7,
        }
        if json_mode:
            payload["response_format"] = {"type": "json_object"}

        headers: dict[str, str] = {"Content-Type": "application/json"}
        if self._api_key:
            headers["Authorization"] = f"Bearer {self._api_key}"

        url = f"{self._base_url}/chat/completions"
        last_error: Exception | None = None

        for attempt in range(1, self._max_retries + 1):
            try:
                with httpx.Client(timeout=60.0) as client:
                    response = client.post(url, headers=headers, json=payload)
                    response.raise_for_status()
                    data = response.json()
                    result = data["choices"][0]["message"]["content"] or ""
                    log.info(
                        "openai_compatible.generate.success",
                        model=self._model,
                        attempt=attempt,
                        chars=len(result),
                    )
                    return result
            except (httpx.TimeoutException, httpx.HTTPError, KeyError) as exc:
                last_error = exc
                log.warning(
                    "openai_compatible.generate.retry",
                    model=self._model,
                    attempt=attempt,
                    error=str(exc),
                )
                if attempt < self._max_retries:
                    time.sleep(self._retry_backoff_s * attempt)

        assert last_error is not None
        log.error("openai_compatible.generate.failed", model=self._model, error=str(last_error))
        raise last_error

    async def health_check(self) -> bool:
        return await asyncio.to_thread(self._health_check_sync)

    def _health_check_sync(self) -> bool:
        if not self._api_key and "localhost" not in self._base_url:
            return False
        try:
            headers = {}
            if self._api_key:
                headers["Authorization"] = f"Bearer {self._api_key}"
            with httpx.Client(timeout=10) as client:
                response = client.get(f"{self._base_url}/models", headers=headers)
                return response.status_code in (200, 401, 403)
        except httpx.HTTPError:
            return False
