"""
Tag model for labeling materials.
"""

from datetime import datetime
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Table, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

if TYPE_CHECKING:
    from app.models.material import Material


# Association table for materials and tags
material_tags = Table(
    "material_tags",
    Base.metadata,
    Column(
        "material_id",
        Integer,
        ForeignKey("materials.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    Column(
        "tag_id",
        Integer,
        ForeignKey("tags.id", ondelete="CASCADE"),
        primary_key=True,
    ),
)


class Tag(Base):
    """Tag model for labeling materials."""

    __tablename__ = "tags"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)

    # Bilingual names
    name_ru: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    name_kk: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)

    # URL slug
    slug: Mapped[str] = mapped_column(String(100), unique=True, index=True, nullable=False)

    # Statistics
    usage_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    # Relationships
    materials: Mapped[List["Material"]] = relationship(
        "Material", secondary=material_tags, back_populates="tags"
    )

    def __repr__(self) -> str:
        return f"<Tag(id={self.id}, name={self.name_ru}, usage={self.usage_count})>"

    @property
    def name(self) -> str:
        """Get name in default language."""
        return self.name_ru


# Alias for imports
MaterialTag = material_tags
