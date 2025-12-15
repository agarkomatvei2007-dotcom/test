"""
Collection model for organizing user's favorite materials.
"""

from datetime import datetime
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Table,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

if TYPE_CHECKING:
    from app.models.user import User
    from app.models.material import Material


# Association table for collections and materials
collection_materials = Table(
    "collection_materials",
    Base.metadata,
    Column(
        "collection_id",
        Integer,
        ForeignKey("collections.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    Column(
        "material_id",
        Integer,
        ForeignKey("materials.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    Column("sort_order", Integer, default=0),
    Column("added_at", DateTime(timezone=True), server_default=func.now()),
)


class Collection(Base):
    """Collection model for organizing materials."""

    __tablename__ = "collections"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )

    # Bilingual titles
    title_ru: Mapped[str] = mapped_column(String(255), nullable=False)
    title_kk: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    # Description
    description_ru: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    description_kk: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # URL slug
    slug: Mapped[str] = mapped_column(String(300), unique=True, index=True, nullable=False)

    # Cover image
    cover_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)

    # Visibility
    is_public: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_featured: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    # Statistics
    materials_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    views_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    likes_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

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
    user: Mapped["User"] = relationship("User", back_populates="collections")
    materials: Mapped[List["Material"]] = relationship(
        "Material", secondary=collection_materials
    )

    def __repr__(self) -> str:
        return f"<Collection(id={self.id}, title={self.title_ru}, user={self.user_id})>"

    @property
    def title(self) -> str:
        """Get title in default language."""
        return self.title_ru

    @property
    def description(self) -> Optional[str]:
        """Get description in default language."""
        return self.description_ru


# Alias for imports
CollectionMaterial = collection_materials
