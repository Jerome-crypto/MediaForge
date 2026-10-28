"""Multilingual Translation Service for MediaForge Content Studio."""
from __future__ import annotations

import json
import uuid
from typing import Any

from sqlalchemy import select as sa_select
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.providers import get_llm_provider
from app.core.errors import NotFoundError, ValidationError
from app.core.logging import get_logger
from app.models.generated_content import ContentVersion, GeneratedContent
from app.schemas.translation import (
    TranslateContentRequest,
    TranslateTextRequest,
    TranslationResponse,
)

log = get_logger("mediaforge.services.translation")

LANGUAGE_NAMES: dict[str, str] = {
    "sw": "Kiswahili (Swahili)",
    "fr": "Français (French)",
    "rw": "Ikinyarwanda (Kinyarwanda)",
    "lg": "Oluganda (Luganda)",
    "am": "አማርኛ (Amharic)",
    "yo": "Èdè Yorùbá (Yoruba)",
    "ar": "العربية (Arabic)",
    "es": "Español (Spanish)",
    "pt": "Português (Portuguese)",
    "en": "English",
}

LANGUAGE_CULTURAL_GUIDES: dict[str, str] = {
    "sw": "Use natural, idiomatic East African Swahili suitable for broadcasting, podcasts, and community media.",
    "rw": "Use authentic, grammatically accurate Kinyarwanda with standard orthography.",
    "lg": "Use natural, conversational Luganda as spoken in media and storytelling.",
    "am": "Use standard Ethiopian Amharic script (Ge'ez) with natural journalistic phrasing.",
    "yo": "Use standard Yoruba with accurate tonal nuances where appropriate for speech.",
    "fr": "Use polished francophone African media style, clear and engaging.",
    "ar": "Use Modern Standard Arabic (Fusha) suitable for news and media production.",
}


class TranslationService:
    """Translates scripts, podcasts, stories, and social copy into African and international languages."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self._llm = get_llm_provider()

    async def translate_generated_content(
        self,
        user_id: uuid.UUID,
        content_id: uuid.UUID,
        request: TranslateContentRequest,
    ) -> TranslationResponse:
        """Translates a GeneratedContent record and stores it as a new ContentVersion."""
        target_lang = request.target_language.lower().strip()
        lang_name = LANGUAGE_NAMES.get(target_lang, target_lang.upper())

        # 1. Fetch content from DB
        stmt = sa_select(GeneratedContent).where(GeneratedContent.id == content_id)
        result = await self._session.execute(stmt)
        content = result.scalar_one_or_none()
        if not content:
            raise NotFoundError(f"Generated content {content_id} not found")

        # Get latest version text
        version_stmt = (
            sa_select(ContentVersion)
            .where(ContentVersion.generated_content_id == content_id)
            .order_by(ContentVersion.created_at.desc())
        )
        versions_res = await self._session.execute(version_stmt)
        latest_version = versions_res.scalars().first()

        source_text = latest_version.content if latest_version else ""
        if not source_text:
            raise ValidationError("Content has no text body to translate.")

        # 2. Perform AI Translation
        translated_text = await self._perform_translation(
            text=source_text,
            target_lang=target_lang,
            content_type=content.content_type,
            style=request.style,
            custom_instructions=request.custom_instructions,
        )

        # 3. Save as new ContentVersion
        new_version_id = uuid.uuid4()
        meta = {
            "target_language": target_lang,
            "language_name": lang_name,
            "translated_at": uuid.uuid4().hex[:6],
        }
        new_version = ContentVersion(
            id=new_version_id,
            generated_content_id=content_id,
            version=f"trans_{target_lang}",
            title=f"[{target_lang.upper()}] {latest_version.title if latest_version else content.content_type}",
            content=translated_text,
            metadata_json=json.dumps(meta),
        )
        self._session.add(new_version)
        await self._session.commit()

        log.info(
            "translation.content_translated",
            content_id=str(content_id),
            target_lang=target_lang,
            words=len(translated_text.split()),
        )

        return TranslationResponse(
            id=new_version_id,
            generated_content_id=content_id,
            target_language=target_lang,
            language_name=lang_name,
            original_text=source_text,
            translated_text=translated_text,
            word_count=len(translated_text.split()),
        )

    async def translate_text(
        self,
        request: TranslateTextRequest,
    ) -> TranslationResponse:
        """Translates arbitrary text into the target language."""
        target_lang = request.target_language.lower().strip()
        lang_name = LANGUAGE_NAMES.get(target_lang, target_lang.upper())

        translated_text = await self._perform_translation(
            text=request.text,
            target_lang=target_lang,
            content_type=request.content_type,
        )

        return TranslationResponse(
            target_language=target_lang,
            language_name=lang_name,
            original_text=request.text,
            translated_text=translated_text,
            word_count=len(translated_text.split()),
        )

    async def _perform_translation(
        self,
        text: str,
        target_lang: str,
        content_type: str = "general",
        style: str | None = None,
        custom_instructions: str | None = None,
    ) -> str:
        """Prompts Groq Llama 3.3 70B / Ollama with linguistic system instructions."""
        lang_name = LANGUAGE_NAMES.get(target_lang, target_lang.upper())
        cultural_guide = LANGUAGE_CULTURAL_GUIDES.get(target_lang, "Translate naturally and accurately.")

        system_prompt = (
            f"You are a master native translator, multilingual linguist, and media producer specializing in {lang_name}.\n"
            f"Guidance: {cultural_guide}\n\n"
            "Rules for translation:\n"
            "1. Preserve ALL markdown formatting, bold tags, bullet points, headers, and emojis.\n"
            "2. Preserve speaker markers exactly as written (e.g. `[Host 1]:`, `**Speaker 2:**`, `[Narrator]:`).\n"
            "3. If timestamps exist (e.g. `[00:01:23]`), keep them completely unchanged.\n"
            "4. Adapt idioms and cultural phrasing naturally for target speakers without losing original meaning.\n"
            "5. OUTPUT ONLY THE TRANSLATED TEXT. Never include introductory notes, translation comments, or quotes around the response."
        )

        user_prompt = f"Please translate the following {content_type} into {lang_name} ({target_lang}):\n\n{text}"
        if custom_instructions:
            user_prompt += f"\n\nSpecific guidelines: {custom_instructions}"

        result = await self._llm.generate(
            prompt=user_prompt,
            system_prompt=system_prompt,
        )
        return result.strip()
