"""
Notification model for user notifications.
"""

from datetime import datetime
from enum import Enum as PyEnum
from typing import TYPE_CHECKING, Optional

from sqlalchemy import Boolean, DateTime, Enum, ForeignKey, String, Text, func, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

if TYPE_CHECKING:
    from app.models.user import User


class NotificationType(str, PyEnum):
    """Notification type enumeration."""

    # Material related
    MATERIAL_APPROVED = "material_approved"
    MATERIAL_REJECTED = "material_rejected"
    MATERIAL_COMMENT = "material_comment"
    MATERIAL_RATING = "material_rating"

    # Social
    NEW_FOLLOWER = "new_follower"
    COMMENT_REPLY = "comment_reply"
    MENTION = "mention"

    # System
    SYSTEM = "system"
    WELCOME = "welcome"
    ACCOUNT_VERIFIED = "account_verified"

    # Recommendations
    NEW_MATERIAL = "new_material"
    WEEKLY_DIGEST = "weekly_digest"


class Notification(Base):
    """Notification model for user alerts."""

    __tablename__ = "notifications"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )

    # Notification type
    type: Mapped[NotificationType] = mapped_column(
        Enum(NotificationType), nullable=False, index=True
    )

    # Content (bilingual)
    title_ru: Mapped[str] = mapped_column(String(255), nullable=False)
    title_kk: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    message_ru: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    message_kk: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Link to related content
    link: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)

    # Related entity (for linking to materials, comments, etc.)
    related_id: Mapped[Optional[int]] = mapped_column(nullable=True)
    related_type: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)

    # Status
    is_read: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_email_sent: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    read_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    # Relationships
    user: Mapped["User"] = relationship("User", back_populates="notifications")

    # Indexes
    __table_args__ = (
        Index("idx_notification_user", "user_id"),
        Index("idx_notification_user_unread", "user_id", "is_read"),
        Index("idx_notification_created", "created_at"),
    )

    def __repr__(self) -> str:
        return f"<Notification(id={self.id}, type={self.type}, user={self.user_id})>"

    @property
    def title(self) -> str:
        """Get title in default language."""
        return self.title_ru

    @property
    def message(self) -> Optional[str]:
        """Get message in default language."""
        return self.message_ru
