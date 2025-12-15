"""
Favorite model for user's bookmarked materials.
"""

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, func, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

if TYPE_CHECKING:
    from app.models.user import User
    from app.models.material import Material


class Favorite(Base):
    """Favorite model for bookmarking materials."""

    __tablename__ = "favorites"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    material_id: Mapped[int] = mapped_column(
        ForeignKey("materials.id", ondelete="CASCADE"), nullable=False, index=True
    )

    # Timestamp
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    # Relationships
    user: Mapped["User"] = relationship("User")
    material: Mapped["Material"] = relationship("Material")

    # Constraints
    __table_args__ = (
        UniqueConstraint("user_id", "material_id", name="uq_favorite_user_material"),
    )

    def __repr__(self) -> str:
        return f"<Favorite(user={self.user_id}, material={self.material_id})>"
