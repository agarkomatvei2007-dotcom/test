"""
Category model for organizing materials.
"""

from datetime import datetime
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

if TYPE_CHECKING:
    from app.models.material import Material


class Category(Base):
    """Category model for material organization."""

    __tablename__ = "categories"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)

    # Bilingual names
    name_ru: Mapped[str] = mapped_column(String(255), nullable=False)
    name_kk: Mapped[str] = mapped_column(String(255), nullable=False)

    # URL slug
    slug: Mapped[str] = mapped_column(String(100), unique=True, index=True, nullable=False)

    # Hierarchy
    parent_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("categories.id", ondelete="SET NULL"), nullable=True, index=True
    )

    # Details
    description_ru: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    description_kk: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    icon: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    image_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    color: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)

    # Sorting and visibility
    sort_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    is_active: Mapped[bool] = mapped_column(default=True, nullable=False)
    is_featured: Mapped[bool] = mapped_column(default=False, nullable=False)

    # Statistics
    materials_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    # Relationships
    parent: Mapped[Optional["Category"]] = relationship(
        "Category", remote_side=[id], back_populates="children"
    )
    children: Mapped[List["Category"]] = relationship(
        "Category", back_populates="parent", cascade="all, delete-orphan"
    )
    materials: Mapped[List["Material"]] = relationship(
        "Material", secondary="material_categories", back_populates="categories"
    )

    def __repr__(self) -> str:
        return f"<Category(id={self.id}, name={self.name_ru}, slug={self.slug})>"

    @property
    def name(self) -> str:
        """Get name in default language."""
        return self.name_ru

    @property
    def description(self) -> Optional[str]:
        """Get description in default language."""
        return self.description_ru

    @property
    def full_path(self) -> str:
        """Get full category path (e.g., 'Parent > Child > This')."""
        path_parts = [self.name_ru]
        current = self.parent
        while current:
            path_parts.insert(0, current.name_ru)
            current = current.parent
        return " > ".join(path_parts)

    @property
    def depth(self) -> int:
        """Get category depth in hierarchy."""
        depth = 0
        current = self.parent
        while current:
            depth += 1
            current = current.parent
        return depth
