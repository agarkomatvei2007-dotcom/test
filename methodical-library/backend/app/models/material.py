"""
Material and MaterialFile models for educational content.
"""

from datetime import datetime
from enum import Enum as PyEnum
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import (
    BigInteger,
    Boolean,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    func,
    Index,
)
from sqlalchemy.dialects.postgresql import TSVECTOR
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

if TYPE_CHECKING:
    from app.models.user import User
    from app.models.category import Category
    from app.models.tag import Tag
    from app.models.rating import Rating
    from app.models.comment import Comment


class MaterialType(str, PyEnum):
    """Material type enumeration."""

    VIDEO = "video"
    DOCUMENT = "document"
    PRESENTATION = "presentation"
    AUDIO = "audio"
    IMAGE = "image"


class MaterialStatus(str, PyEnum):
    """Material status enumeration."""

    DRAFT = "draft"
    PENDING = "pending"
    PUBLISHED = "published"
    REJECTED = "rejected"
    ARCHIVED = "archived"


class FileType(str, PyEnum):
    """File type enumeration for material files."""

    ORIGINAL = "original"
    CONVERTED = "converted"
    THUMBNAIL = "thumbnail"
    SUBTITLE = "subtitle"
    PREVIEW = "preview"
    HLS_MASTER = "hls_master"
    HLS_SEGMENT = "hls_segment"


# Association table for materials and categories
material_categories = Base.metadata.tables.get("material_categories")
if material_categories is None:
    from sqlalchemy import Table, Column

    material_categories = Table(
        "material_categories",
        Base.metadata,
        Column(
            "material_id",
            Integer,
            ForeignKey("materials.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        Column(
            "category_id",
            Integer,
            ForeignKey("categories.id", ondelete="CASCADE"),
            primary_key=True,
        ),
    )


class Material(Base):
    """Material model for educational content."""

    __tablename__ = "materials"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    author_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )

    # Titles and descriptions (bilingual)
    title_ru: Mapped[str] = mapped_column(String(500), nullable=False)
    title_kk: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    description_ru: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    description_kk: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Slug for SEO-friendly URLs
    slug: Mapped[str] = mapped_column(String(600), unique=True, index=True, nullable=False)

    # Type and status
    material_type: Mapped[MaterialType] = mapped_column(
        Enum(MaterialType), nullable=False, index=True
    )
    status: Mapped[MaterialStatus] = mapped_column(
        Enum(MaterialStatus), default=MaterialStatus.DRAFT, nullable=False, index=True
    )

    # Statistics
    views_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    downloads_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    rating_avg: Mapped[float] = mapped_column(
        Numeric(3, 2), default=0.00, nullable=False
    )
    rating_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    favorites_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    # Media properties
    duration: Mapped[Optional[int]] = mapped_column(
        Integer, nullable=True
    )  # seconds for video/audio
    file_size: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
    language: Mapped[str] = mapped_column(String(10), default="ru", nullable=False)

    # Education level and subject
    education_level: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    subject: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    grade: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)

    # External video integration
    external_video_url: Mapped[Optional[str]] = mapped_column(String(1000), nullable=True)
    external_video_id: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    external_video_platform: Mapped[Optional[str]] = mapped_column(
        String(50), nullable=True
    )  # youtube, vimeo

    # Processing status
    is_processing: Mapped[bool] = mapped_column(Boolean, default=False)
    processing_error: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Moderation
    moderation_comment: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    moderated_by: Mapped[Optional[int]] = mapped_column(
        ForeignKey("users.id"), nullable=True
    )
    moderated_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    # Full-text search vector
    search_vector: Mapped[Optional[str]] = mapped_column(TSVECTOR, nullable=True)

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
    published_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    # Relationships
    author: Mapped["User"] = relationship("User", back_populates="materials")
    files: Mapped[List["MaterialFile"]] = relationship(
        "MaterialFile", back_populates="material", cascade="all, delete-orphan"
    )
    categories: Mapped[List["Category"]] = relationship(
        "Category", secondary=material_categories, back_populates="materials"
    )
    tags: Mapped[List["Tag"]] = relationship(
        "Tag", secondary="material_tags", back_populates="materials"
    )
    ratings: Mapped[List["Rating"]] = relationship(
        "Rating", back_populates="material", cascade="all, delete-orphan"
    )
    comments: Mapped[List["Comment"]] = relationship(
        "Comment", back_populates="material", cascade="all, delete-orphan"
    )

    # Indexes
    __table_args__ = (
        Index("idx_materials_author", "author_id"),
        Index("idx_materials_status", "status"),
        Index("idx_materials_type", "material_type"),
        Index("idx_materials_created", "created_at"),
        Index("idx_materials_rating", "rating_avg"),
        Index("idx_materials_search", "search_vector", postgresql_using="gin"),
    )

    def __repr__(self) -> str:
        return f"<Material(id={self.id}, title={self.title_ru[:30]}...)>"

    @property
    def title(self) -> str:
        """Get title in default language."""
        return self.title_ru

    @property
    def description(self) -> Optional[str]:
        """Get description in default language."""
        return self.description_ru

    @property
    def thumbnail_url(self) -> Optional[str]:
        """Get thumbnail URL from files."""
        for file in self.files:
            if file.file_type == FileType.THUMBNAIL:
                return file.file_url
        return None

    @property
    def original_file(self) -> Optional["MaterialFile"]:
        """Get original file."""
        for file in self.files:
            if file.file_type == FileType.ORIGINAL:
                return file
        return None


class MaterialFile(Base):
    """File associated with a material (original, converted, thumbnails, etc.)."""

    __tablename__ = "material_files"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    material_id: Mapped[int] = mapped_column(
        ForeignKey("materials.id", ondelete="CASCADE"), nullable=False, index=True
    )

    file_type: Mapped[FileType] = mapped_column(Enum(FileType), nullable=False)
    file_path: Mapped[str] = mapped_column(String(1000), nullable=False)
    file_url: Mapped[str] = mapped_column(String(1000), nullable=False)
    file_name: Mapped[str] = mapped_column(String(500), nullable=False)
    mime_type: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    file_size: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)

    # Video specific
    resolution: Mapped[Optional[str]] = mapped_column(
        String(20), nullable=True
    )  # 720p, 1080p
    bitrate: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    duration: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)

    # Subtitle specific
    language: Mapped[Optional[str]] = mapped_column(String(10), nullable=True)

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    # Relationships
    material: Mapped["Material"] = relationship("Material", back_populates="files")

    def __repr__(self) -> str:
        return f"<MaterialFile(id={self.id}, type={self.file_type}, material_id={self.material_id})>"
