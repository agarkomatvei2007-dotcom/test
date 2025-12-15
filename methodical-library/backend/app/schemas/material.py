"""
Material schemas for request/response validation.
"""

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field, field_validator

from app.models.material import MaterialType, MaterialStatus, FileType
from app.schemas.user import UserListItem
from app.schemas.category import CategoryResponse
from app.schemas.tag import TagResponse


class MaterialBase(BaseModel):
    """Base material schema."""

    title_ru: str = Field(..., min_length=3, max_length=500)
    title_kk: Optional[str] = Field(None, max_length=500)
    description_ru: Optional[str] = Field(None, max_length=10000)
    description_kk: Optional[str] = Field(None, max_length=10000)
    material_type: MaterialType
    language: str = Field(default="ru", pattern="^(ru|kk|en)$")
    education_level: Optional[str] = Field(None, max_length=100)
    subject: Optional[str] = Field(None, max_length=255)
    grade: Optional[str] = Field(None, max_length=50)


class MaterialCreate(MaterialBase):
    """Schema for creating a material."""

    category_ids: List[int] = Field(default_factory=list)
    tag_names: List[str] = Field(default_factory=list)
    external_video_url: Optional[str] = Field(None, max_length=1000)

    @field_validator("tag_names")
    @classmethod
    def validate_tags(cls, v: List[str]) -> List[str]:
        """Validate and clean tag names."""
        return [tag.strip().lower() for tag in v if tag.strip()][:20]


class MaterialUpdate(BaseModel):
    """Schema for updating a material."""

    title_ru: Optional[str] = Field(None, min_length=3, max_length=500)
    title_kk: Optional[str] = Field(None, max_length=500)
    description_ru: Optional[str] = Field(None, max_length=10000)
    description_kk: Optional[str] = Field(None, max_length=10000)
    language: Optional[str] = Field(None, pattern="^(ru|kk|en)$")
    education_level: Optional[str] = Field(None, max_length=100)
    subject: Optional[str] = Field(None, max_length=255)
    grade: Optional[str] = Field(None, max_length=50)
    category_ids: Optional[List[int]] = None
    tag_names: Optional[List[str]] = None
    status: Optional[MaterialStatus] = None


class MaterialFileResponse(BaseModel):
    """Material file response."""

    id: int
    file_type: FileType
    file_url: str
    file_name: str
    mime_type: Optional[str]
    file_size: Optional[int]
    resolution: Optional[str]
    duration: Optional[int]
    language: Optional[str]

    model_config = {"from_attributes": True}


class MaterialResponse(BaseModel):
    """Material response schema."""

    id: int
    title_ru: str
    title_kk: Optional[str]
    slug: str
    material_type: MaterialType
    status: MaterialStatus
    views_count: int
    downloads_count: int
    rating_avg: float
    rating_count: int
    favorites_count: int
    duration: Optional[int]
    language: str
    thumbnail_url: Optional[str] = None
    created_at: datetime
    published_at: Optional[datetime]

    # Related
    author: UserListItem

    model_config = {"from_attributes": True}


class MaterialList(MaterialResponse):
    """Material list item with categories and tags."""

    categories: List[CategoryResponse] = []
    tags: List[TagResponse] = []

    model_config = {"from_attributes": True}


class MaterialDetail(MaterialList):
    """Detailed material response."""

    description_ru: Optional[str]
    description_kk: Optional[str]
    education_level: Optional[str]
    subject: Optional[str]
    grade: Optional[str]
    file_size: Optional[int]
    external_video_url: Optional[str]
    external_video_platform: Optional[str]
    is_processing: bool
    processing_error: Optional[str]
    files: List[MaterialFileResponse] = []
    updated_at: datetime

    # User interaction (set by API)
    is_favorited: bool = False
    user_rating: Optional[int] = None

    model_config = {"from_attributes": True}


class MaterialStatusUpdate(BaseModel):
    """Schema for updating material status (moderation)."""

    status: MaterialStatus
    moderation_comment: Optional[str] = Field(None, max_length=2000)


class MaterialStats(BaseModel):
    """Material statistics."""

    total_views: int
    total_downloads: int
    unique_viewers: int
    average_rating: float
    total_ratings: int
    total_comments: int
    favorites_count: int


class MaterialFilter(BaseModel):
    """Material filter parameters."""

    material_type: Optional[MaterialType] = None
    status: Optional[MaterialStatus] = None
    category_id: Optional[int] = None
    tag_id: Optional[int] = None
    author_id: Optional[int] = None
    language: Optional[str] = None
    education_level: Optional[str] = None
    subject: Optional[str] = None
    grade: Optional[str] = None
    min_rating: Optional[float] = Field(None, ge=0, le=5)
    date_from: Optional[datetime] = None
    date_to: Optional[datetime] = None


class BulkMaterialAction(BaseModel):
    """Bulk action on materials."""

    material_ids: List[int] = Field(..., min_length=1, max_length=100)
    action: str = Field(..., pattern="^(publish|reject|archive|delete)$")
    comment: Optional[str] = None
