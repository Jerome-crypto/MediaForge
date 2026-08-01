"""Settings management API router for AI provider configuration."""
from __future__ import annotations

from typing import Literal
from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel

from app.ai.providers import get_llm_provider
from app.core.config import get_settings

router = APIRouter(prefix="/settings", tags=["settings"])


class AISettingsResponse(BaseModel):
    llm_provider_type: str
    llm_base_url: str
    llm_model: str
    has_api_key: bool
    whisper_provider: str
    available_providers: list[dict[str, str]]
    preset_models: dict[str, list[str]]


class UpdateAISettingsRequest(BaseModel):
    llm_provider_type: Literal["groq", "openai_compatible", "huggingface", "ollama"] | None = None
    llm_api_key: str | None = None
    llm_base_url: str | None = None
    llm_model: str | None = None
    whisper_provider: Literal["groq", "local"] | None = None


class TestConnectionResponse(BaseModel):
    success: bool
    message: str
    provider: str
    model: str


@router.get("", response_model=AISettingsResponse)
def get_ai_settings() -> AISettingsResponse:
    settings = get_settings()
    has_key = bool(settings.groq_api_key or settings.llm_api_key)
    
    return AISettingsResponse(
        llm_provider_type=settings.llm_provider_type,
        llm_base_url=settings.llm_base_url,
        llm_model=settings.llm_model,
        has_api_key=has_key,
        whisper_provider=settings.whisper_provider,
        available_providers=[
            {"id": "groq", "name": "Groq Cloud API (Fast & Free Tier)", "badge": "Recommended"},
            {"id": "huggingface", "name": "Hugging Face Inference API", "badge": "Open Source"},
            {"id": "openai_compatible", "name": "Custom OpenAI-Compatible API", "badge": "Generic"},
            {"id": "ollama", "name": "Ollama (Local GPU Host)", "badge": "Self-Hosted"},
        ],
        preset_models={
            "groq": ["llama-3.3-70b-versatile", "qwen-2.5-72b", "mixtral-8x7b-32768", "deepseek-r1-distill-llama-70b"],
            "huggingface": ["Qwen/Qwen2.5-72B-Instruct", "meta-llama/Llama-3.3-70B-Instruct", "mistralai/Mistral-7B-Instruct-v0.3"],
            "openai_compatible": ["llama-3.3-70b-versatile", "qwen-2.5-72b", "deepseek-v3"],
            "ollama": ["qwen3", "qwen2.5", "llama3", "mistral"],
        },
    )


@router.patch("", response_model=AISettingsResponse)
def update_ai_settings(req: UpdateAISettingsRequest) -> AISettingsResponse:
    settings = get_settings()

    if req.llm_provider_type is not None:
        settings.llm_provider_type = req.llm_provider_type
    if req.llm_api_key is not None:
        settings.llm_api_key = req.llm_api_key
        if settings.llm_provider_type == "groq":
            settings.groq_api_key = req.llm_api_key
    if req.llm_base_url is not None:
        settings.llm_base_url = req.llm_base_url
    if req.llm_model is not None:
        settings.llm_model = req.llm_model
    if req.whisper_provider is not None:
        settings.whisper_provider = req.whisper_provider

    return get_ai_settings()


@router.post("/test", response_model=TestConnectionResponse)
async def test_ai_connection() -> TestConnectionResponse:
    provider = get_llm_provider()
    try:
        response = await provider.generate("Respond with the word 'OK' if you can read this.", system_prompt="You are a health check assistant.")
        if response and len(response.strip()) > 0:
            settings = get_settings()
            return TestConnectionResponse(
                success=True,
                message=f"Connection successful! Model response: '{response.strip()[:60]}'",
                provider=settings.llm_provider_type,
                model=settings.llm_model,
            )
        raise ValueError("Received empty response from LLM provider")
    except Exception as exc:
        settings = get_settings()
        return TestConnectionResponse(
            success=False,
            message=f"Connection failed: {str(exc)}",
            provider=settings.llm_provider_type,
            model=settings.llm_model,
        )
