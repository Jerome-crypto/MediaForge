"""LLM provider implementations and factory."""
from __future__ import annotations

from app.ai.providers.base import LLMProvider
from app.ai.providers.ollama import OllamaProvider
from app.ai.providers.openai_compatible import OpenAICompatibleProvider
from app.core.config import get_settings


def get_llm_provider() -> LLMProvider:
    """Return the configured LLM provider instance based on application settings."""
    settings = get_settings()
    provider_type = settings.llm_provider_type.lower()

    if provider_type == "ollama":
        return OllamaProvider(settings)
    
    # Default to OpenAI-compatible provider (Groq, Hugging Face, OpenRouter, DeepInfra, etc.)
    return OpenAICompatibleProvider(settings)


__all__ = [
    "LLMProvider",
    "OllamaProvider",
    "OpenAICompatibleProvider",
    "get_llm_provider",
]
