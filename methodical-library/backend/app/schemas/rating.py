"""
Rating schemas.
"""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field

from app.schemas.user import UserListItem


class RatingBase(BaseModel):
    """Base rating schema."""

    rating: int = Field(..., ge=1, le=5)
    review: Optional[str] = Field(None, max_length=5000)


class RatingCreate(RatingBase):
    """Schema for creating a rating."""

    pass


class RatingUpdate(BaseModel):
    """Schema for updating a rating."""

    rating: Optional[int] = Field(None, ge=1, le=5)
    review: Optional[str] = Field(None, max_length=5000)


class RatingResponse(BaseModel):
    """Rating response schema."""

    id: int
    rating: int
    review: Optional[str]
    is_helpful_count: int
    created_at: datetime
    updated_at: datetime
    user: UserListItem

    model_config = {"from_attributes": True}


class RatingStats(BaseModel):
    """Rating statistics for a material."""

    average: float
    count: int
    distribution: dict[int, int]  # {1: count, 2: count, ...5: count}


class MarkHelpfulRequest(BaseModel):
    """Request to mark a review as helpful."""

    is_helpful: bool = True
