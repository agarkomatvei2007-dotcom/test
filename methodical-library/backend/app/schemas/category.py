"""
Category schemas.
"""

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field


class CategoryBase(BaseModel):
    """Base category schema."""

    name_ru: str = Field(..., min_length=2, max_length=255)
    name_kk: str = Field(..., min_length=2, max_length=255)
    slug: str = Field(..., min_length=2, max_length=100, pattern="^[a-z0-9-]+$")
    description_ru: Optional[str] = Field(None, max_length=2000)
    description_kk: Optional[str] = Field(None, max_length=2000)
    icon: Optional[str] = Field(None, max_length=100)
    color: Optional[str] = Field(None, max_length=20)


class CategoryCreate(CategoryBase):
    """Schema for creating a category."""

    parent_id: Optional[int] = None
    sort_order: int = Field(default=0, ge=0)
    is_active: bool = True
    is_featured: bool = False


class CategoryUpdate(BaseModel):
    """Schema for updating a category."""

    name_ru: Optional[str] = Field(None, min_length=2, max_length=255)
    name_kk: Optional[str] = Field(None, min_length=2, max_length=255)
    slug: Optional[str] = Field(None, min_length=2, max_length=100, pattern="^[a-z0-9-]+$")
    description_ru: Optional[str] = Field(None, max_length=2000)
    description_kk: Optional[str] = Field(None, max_length=2000)
    icon: Optional[str] = Field(None, max_length=100)
    color: Optional[str] = Field(None, max_length=20)
    parent_id: Optional[int] = None
    sort_order: Optional[int] = Field(None, ge=0)
    is_active: Optional[bool] = None
    is_featured: Optional[bool] = None
    image_url: Optional[str] = None


class CategoryResponse(BaseModel):
    """Category response schema."""

    id: int
    name_ru: str
    name_kk: str
    slug: str
    icon: Optional[str]
    color: Optional[str]
    materials_count: int
    is_active: bool

    model_config = {"from_attributes": True}


class CategoryDetail(CategoryResponse):
    """Detailed category response."""

    description_ru: Optional[str]
    description_kk: Optional[str]
    image_url: Optional[str]
    parent_id: Optional[int]
    sort_order: int
    is_featured: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class CategoryTree(CategoryDetail):
    """Category with children for tree structure."""

    children: List["CategoryTree"] = []
    depth: int = 0
    full_path: str = ""

    model_config = {"from_attributes": True}


# Update forward reference
CategoryTree.model_rebuild()


class CategoryWithPath(CategoryResponse):
    """Category with breadcrumb path."""

    path: List[CategoryResponse] = []

    model_config = {"from_attributes": True}
