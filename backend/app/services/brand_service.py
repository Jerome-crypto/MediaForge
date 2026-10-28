"""Brand Profile Service for managing brand identities and injecting brand personas into AI workflows."""
from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import select as sa_select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import NotFoundError
from app.core.logging import get_logger
from app.models.brand import BrandProfile
from app.schemas.brand import BrandProfileCreate, BrandProfileResponse, BrandProfileUpdate
from app.storage.minio import UPLOADS_BUCKET, signed_url

log = get_logger("mediaforge.services.brand")


class BrandService:
    """Manages brand identities, color palettes, tone of voice, and injects brand context."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_or_create_default(self, user_id: uuid.UUID) -> BrandProfileResponse:
        """Fetch the user's active brand profile, or initialize a default profile."""
        stmt = (
            sa_select(BrandProfile)
            .where(BrandProfile.user_id == user_id)
            .order_by(BrandProfile.is_default.desc(), BrandProfile.created_at.desc())
        )
        res = await self._session.execute(stmt)
        brand = res.scalars().first()

        if not brand:
            brand_id = uuid.uuid4()
            brand = BrandProfile(
                id=brand_id,
                user_id=user_id,
                name="MediaForge Creator",
                tagline="Transforming Raw Media into Impactful Content",
                tone_of_voice="Inspirational & Engaging",
                primary_color="#15803D",
                secondary_color="#FACC15",
                hashtags="#MediaForge #Impact #Storytelling",
                guidelines="Craft compelling, accessible narratives that inspire positive action.",
                intro_text="Welcome back to our channel.",
                outro_text="Thanks for watching. Don't forget to like and subscribe for more stories.",
                is_default=True,
            )
            self._session.add(brand)
            await self._session.commit()
            log.info("brand.created_default", user_id=str(user_id), brand_id=str(brand_id))

        return self._to_response(brand)

    async def update_brand(
        self,
        user_id: uuid.UUID,
        payload: BrandProfileUpdate,
    ) -> BrandProfileResponse:
        """Update the user's active brand profile."""
        stmt = (
            sa_select(BrandProfile)
            .where(BrandProfile.user_id == user_id)
            .order_by(BrandProfile.is_default.desc())
        )
        res = await self._session.execute(stmt)
        brand = res.scalars().first()

        if not brand:
            # Create if doesn't exist
            return await self.get_or_create_default(user_id)

        update_data = payload.model_dump(exclude_unset=True)
        for key, val in update_data.items():
            if val is not None:
                setattr(brand, key, val)

        await self._session.commit()
        await self._session.refresh(brand)
        log.info("brand.updated", user_id=str(user_id), brand_id=str(brand.id))
        return self._to_response(brand)

    async def inject_brand_into_prompt(self, user_id: uuid.UUID, base_prompt: str) -> str:
        """Appends brand persona, tone, tagline, and hashtags to any LLM prompt."""
        try:
            brand = await self.get_or_create_default(user_id)
            guidelines = [
                f"Brand Name: {brand.name}",
                f"Tone of Voice: {brand.tone_of_voice}",
            ]
            if brand.tagline:
                guidelines.append(f"Tagline: {brand.tagline}")
            if brand.hashtags:
                guidelines.append(f"Recommended Hashtags: {brand.hashtags}")
            if brand.guidelines:
                guidelines.append(f"Style Guidelines: {brand.guidelines}")

            brand_block = "\n".join(guidelines)
            return (
                f"{base_prompt}\n\n"
                f"--- BRAND IDENTITY & PERSONA REQUIREMENTS ---\n"
                f"{brand_block}\n"
                f"Ensure the output reflects this brand identity, voice tone, and styling."
            )
        except Exception as exc:
            log.warning("brand.inject_failed", error=str(exc))
            return base_prompt

    def _to_response(self, brand: BrandProfile) -> BrandProfileResponse:
        logo_url = None
        if brand.logo_storage_path:
            logo_url = signed_url(UPLOADS_BUCKET, brand.logo_storage_path)

        return BrandProfileResponse(
            id=brand.id,
            user_id=brand.user_id,
            name=brand.name,
            tagline=brand.tagline,
            tone_of_voice=brand.tone_of_voice,
            primary_color=brand.primary_color,
            secondary_color=brand.secondary_color,
            hashtags=brand.hashtags,
            guidelines=brand.guidelines,
            intro_text=brand.intro_text,
            outro_text=brand.outro_text,
            logo_storage_path=brand.logo_storage_path,
            logo_url=logo_url,
            is_default=brand.is_default,
        )
