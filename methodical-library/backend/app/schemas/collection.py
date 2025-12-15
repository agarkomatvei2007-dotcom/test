"""
Collection schemas.
"""

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field

from app.schemas.user import UserListItem


class CollectionBase(BaseModel):
    """Base collection schema."""

    title_ru: str = Field(..., min_length=3, max_length=255)
    title_kk: Optional[str] = Field(None, max_length=255)
    description_ru: Optional[str] = Field(None, max_length=2000)
    description_kk: Optional[str] = Field(None, max_length=2000)
    is_public: bool = True


class CollectionCreate(CollectionBase):
    """Schema for creating a collection."""

    material_ids: List[int] = Field(default_factory=list)


class CollectionUpdate(BaseModel):
    """Schema for updating a collection."""

    title_ru: Optional[str] = Field(None, min_length=3, max_length=255)
    title_kk: Optional[str] = Field(None, max_length=255)
    description_ru: Optional[str] = Field(None, max_length=2000)
    description_kk: Optional[str] = Field(None, max_length=2000)
    is_public: Optional[bool] = None
    cover_url: Optional[str] = None


class CollectionResponse(BaseModel):
    """Collection response schema."""

    id: int
    title_ru: str
    title_kk: Optional[str]
    slug: str
    cover_url: Optional[str]
    is_public: bool
    materials_count: int
    views_count: int
    likes_count: int
    created_at: datetime
    user: UserListItem

    model_config = {"from_attributes": True}


class CollectionDetail(CollectionResponse):
    """Detailed collection response."""

    description_ru: Optional[str]
    description_kk: Optional[str]
    is_featured: bool
    updated_at: datetime
    # materials will be loaded separately

    model_config = {"from_attributes": True}


class AddMaterialsToCollection(BaseModel):
    """Request to add materials to a collection."""

    material_ids: List[int] = Field(..., min_length=1, max_length=100)


class RemoveMaterialsFromCollection(BaseModel):
    """Request to remove materials from a collection."""

    material_ids: List[int] = Field(..., min_length=1, max_length=100)


class ReorderMaterials(BaseModel):
    """Request to reorder materials in a collection."""

    material_ids: List[int] = Field(..., min_length=1)
