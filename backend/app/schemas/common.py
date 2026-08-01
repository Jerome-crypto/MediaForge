"""Shared schema types."""
from __future__ import annotations

from typing import Generic, TypeVar

from pydantic import BaseModel, ConfigDict, Field

T = TypeVar("T")


class SchemaBase(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class PaginatedResponse(SchemaBase, Generic[T]):
    items: list[T]
    total: int
    limit: int = Field(default=50, ge=1)
    offset: int = Field(default=0, ge=0)
