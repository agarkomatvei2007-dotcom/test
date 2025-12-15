"""
Comment schemas.
"""

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field

from app.schemas.user import UserListItem


class CommentBase(BaseModel):
    """Base comment schema."""

    content: str = Field(..., min_length=1, max_length=5000)


class CommentCreate(CommentBase):
    """Schema for creating a comment."""

    parent_id: Optional[int] = None


class CommentUpdate(BaseModel):
    """Schema for updating a comment."""

    content: str = Field(..., min_length=1, max_length=5000)


class CommentResponse(BaseModel):
    """Comment response schema."""

    id: int
    content: str
    is_edited: bool
    is_deleted: bool
    likes_count: int
    created_at: datetime
    updated_at: datetime
    user: UserListItem
    parent_id: Optional[int]
    replies_count: int = 0

    model_config = {"from_attributes": True}


class CommentWithReplies(CommentResponse):
    """Comment with nested replies."""

    replies: List["CommentWithReplies"] = []

    model_config = {"from_attributes": True}


# Update forward reference
CommentWithReplies.model_rebuild()


class CommentThread(BaseModel):
    """Comment thread for a material."""

    comments: List[CommentWithReplies]
    total_count: int
    has_more: bool


class LikeCommentRequest(BaseModel):
    """Request to like/unlike a comment."""

    like: bool = True
