"""
Activity log model for tracking user actions.
"""

from datetime import datetime
from enum import Enum as PyEnum
from typing import TYPE_CHECKING, Optional

from sqlalchemy import DateTime, Enum, ForeignKey, String, Text, func, Index
from sqlalchemy.dialects.postgresql import INET
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

if TYPE_CHECKING:
    from app.models.user import User
    from app.models.material import Material


class ActivityAction(str, PyEnum):
    """Activity action types."""

    VIEW = "view"
    DOWNLOAD = "download"
    SHARE = "share"
    LIKE = "like"
    COMMENT = "comment"
    RATE = "rate"
    FAVORITE = "favorite"
    UNFAVORITE = "unfavorite"
    SEARCH = "search"
    LOGIN = "login"
    LOGOUT = "logout"
    UPLOAD = "upload"
    UPDATE = "update"
    DELETE = "delete"


class ActivityLog(Base):
    """Activity log model for analytics and history."""

    __tablename__ = "activity_logs"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    user_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    material_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("materials.id", ondelete="SET NULL"), nullable=True, index=True
    )

    # Action details
    action: Mapped[ActivityAction] = mapped_column(
        Enum(ActivityAction), nullable=False, index=True
    )
    details: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Request information
    ip_address: Mapped[Optional[str]] = mapped_column(INET, nullable=True)
    user_agent: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    referer: Mapped[Optional[str]] = mapped_column(String(1000), nullable=True)

    # Session tracking
    session_id: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    # Timestamp
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False, index=True
    )

    # Relationships
    user: Mapped[Optional["User"]] = relationship("User", back_populates="activity_logs")
    material: Mapped[Optional["Material"]] = relationship("Material")

    # Indexes for analytics queries
    __table_args__ = (
        Index("idx_activity_user", "user_id"),
        Index("idx_activity_material", "material_id"),
        Index("idx_activity_action", "action"),
        Index("idx_activity_created", "created_at"),
        Index("idx_activity_user_action", "user_id", "action"),
        Index("idx_activity_material_action", "material_id", "action"),
    )

    def __repr__(self) -> str:
        return f"<ActivityLog(id={self.id}, action={self.action}, user={self.user_id})>"
