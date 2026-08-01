"""User schemas."""
from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import EmailStr, Field

from app.schemas.common import SchemaBase


class UserResponse(SchemaBase):
    id: UUID
    name: str
    email: EmailStr
    role: str
    created_at: datetime
