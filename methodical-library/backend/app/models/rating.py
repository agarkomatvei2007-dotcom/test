"""
Rating model for material reviews.
"""

from datetime import datetime
from typing import TYPE_CHECKING, Optional

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

if TYPE_CHECKING:
    from app.models.user import User
    from app.models.material import Material


class Rating(Base):
    """Rating and review model for materials."""

    __tablename__ = "ratings"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    material_id: Mapped[int] = mapped_column(
        ForeignKey("materials.id", ondelete="CASCADE"), nullable=False, index=True
    )
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )

    # Rating value (1-5)
    rating: Mapped[int] = mapped_column(Integer, nullable=False)

    # Optional review text
    review: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Moderation
    is_approved: Mapped[bool] = mapped_column(default=True, nullable=False)
    is_helpful_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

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
    user: Mapped["User"] = relationship("User", back_populates="ratings")
    material: Mapped["Material"] = relationship("Material", back_populates="ratings")

    # Constraints
    __table_args__ = (
        UniqueConstraint("material_id", "user_id", name="uq_rating_material_user"),
        CheckConstraint("rating >= 1 AND rating <= 5", name="ck_rating_value"),
    )

    def __repr__(self) -> str:
        return f"<Rating(id={self.id}, material={self.material_id}, user={self.user_id}, rating={self.rating})>"
