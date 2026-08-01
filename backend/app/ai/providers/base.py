"""LLM provider protocol."""
from __future__ import annotations

from typing import Protocol


class LLMProvider(Protocol):
    async def generate(
        self,
        prompt: str,
        *,
        system_prompt: str | None = None,
        json_mode: bool = False,
    ) -> str:
        """Generate text from the model."""
        ...

    def generate_sync(
        self,
        prompt: str,
        *,
        system_prompt: str | None = None,
        json_mode: bool = False,
    ) -> str:
        """Synchronous generate for Dramatiq workers."""
        ...

    async def health_check(self) -> bool:
        """Return True if the provider is reachable."""
        ...
