"""
Tag schemas.
"""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class TagBase(BaseModel):
    """Base tag schema."""

    name_ru: str = Field(..., min_length=2, max_length=100)
    name_kk: Optional[str] = Field(None, max_length=100)


class TagCreate(TagBase):
    """Schema for creating a tag."""

    pass


class TagResponse(BaseModel):
    """Tag response schema."""

    id: int
    name_ru: str
    name_kk: Optional[str]
    slug: str
    usage_count: int

    model_config = {"from_attributes": True}


class TagDetail(TagResponse):
    """Detailed tag response."""

    created_at: datetime

    model_config = {"from_attributes": True}


class PopularTag(BaseModel):
    """Popular tag with usage statistics."""

    id: int
    name_ru: str
    name_kk: Optional[str]
    slug: str
    usage_count: int
    trend: Optional[str] = None  # "up", "down", "stable"

    model_config = {"from_attributes": True}
