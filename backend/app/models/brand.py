"""Brand profiles ORM model."""
from __future__ import annotations

import uuid
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, ForeignKey, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPKMixin

if TYPE_CHECKING:
    from app.models.user import User


class BrandProfile(Base, UUIDPKMixin, TimestampMixin):
    __tablename__ = "brand_profiles"

    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    tagline: Mapped[str | None] = mapped_column(String(512), nullable=True)
    tone_of_voice: Mapped[str] = mapped_column(String(128), nullable=False, default="Inspirational & Engaging")
    primary_color: Mapped[str] = mapped_column(String(16), nullable=False, default="#15803D")
    secondary_color: Mapped[str] = mapped_column(String(16), nullable=False, default="#FACC15")
    hashtags: Mapped[str | None] = mapped_column(String(512), nullable=True)
    guidelines: Mapped[str | None] = mapped_column(Text, nullable=True)
    intro_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    outro_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    logo_storage_path: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    is_default: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    user: Mapped[User] = relationship("User", backref="brand_profiles")
