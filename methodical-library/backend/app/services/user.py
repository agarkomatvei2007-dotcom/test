"""
User service for user management operations.
"""

from typing import List, Optional

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User, UserRole
from app.models.material import Material, MaterialStatus


class UserService:
    """Service for user operations."""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_by_id(self, user_id: int) -> Optional[User]:
        """Get user by ID."""
        result = await self.session.execute(
            select(User).where(User.id == user_id)
        )
        return result.scalar_one_or_none()

    async def get_by_email(self, email: str) -> Optional[User]:
        """Get user by email."""
        result = await self.session.execute(
            select(User).where(User.email == email)
        )
        return result.scalar_one_or_none()

    async def get_by_username(self, username: str) -> Optional[User]:
        """Get user by username."""
        result = await self.session.execute(
            select(User).where(User.username == username)
        )
        return result.scalar_one_or_none()

    async def get_user_stats(self, user_id: int) -> dict:
        """Get user statistics."""
        # Materials count
        materials_total = await self.session.scalar(
            select(func.count(Material.id)).where(Material.author_id == user_id)
        )

        materials_published = await self.session.scalar(
            select(func.count(Material.id)).where(
                Material.author_id == user_id,
                Material.status == MaterialStatus.PUBLISHED,
            )
        )

        # Total views
        total_views = await self.session.scalar(
            select(func.sum(Material.views_count)).where(
                Material.author_id == user_id,
                Material.status == MaterialStatus.PUBLISHED,
            )
        )

        # Total downloads
        total_downloads = await self.session.scalar(
            select(func.sum(Material.downloads_count)).where(
                Material.author_id == user_id,
                Material.status == MaterialStatus.PUBLISHED,
            )
        )

        # Average rating
        avg_rating = await self.session.scalar(
            select(func.avg(Material.rating_avg)).where(
                Material.author_id == user_id,
                Material.status == MaterialStatus.PUBLISHED,
                Material.rating_count > 0,
            )
        )

        return {
            "materials_total": materials_total or 0,
            "materials_published": materials_published or 0,
            "total_views": total_views or 0,
            "total_downloads": total_downloads or 0,
            "average_rating": round(avg_rating, 2) if avg_rating else 0,
        }

    async def search_users(
        self,
        query: str,
        role: Optional[UserRole] = None,
        region: Optional[str] = None,
        limit: int = 20,
        offset: int = 0,
    ) -> tuple[List[User], int]:
        """Search users by name, username, or institution."""
        base_query = select(User).where(
            User.is_active == True,
            User.is_banned == False,
        )

        # Search filter
        search_filter = (
            User.username.ilike(f"%{query}%")
            | User.full_name.ilike(f"%{query}%")
            | User.institution.ilike(f"%{query}%")
        )
        base_query = base_query.where(search_filter)

        if role:
            base_query = base_query.where(User.role == role)
        if region:
            base_query = base_query.where(User.region == region)

        # Count
        count_query = select(func.count()).select_from(base_query.subquery())
        total = await self.session.scalar(count_query)

        # Get users
        query = base_query.order_by(User.full_name).offset(offset).limit(limit)
        result = await self.session.execute(query)
        users = result.scalars().all()

        return list(users), total or 0

    async def get_top_authors(self, limit: int = 10) -> List[User]:
        """Get top authors by total views."""
        subquery = (
            select(
                Material.author_id,
                func.sum(Material.views_count).label("total_views"),
            )
            .where(Material.status == MaterialStatus.PUBLISHED)
            .group_by(Material.author_id)
            .subquery()
        )

        query = (
            select(User)
            .join(subquery, User.id == subquery.c.author_id)
            .where(User.is_active == True, User.is_banned == False)
            .order_by(subquery.c.total_views.desc())
            .limit(limit)
        )

        result = await self.session.execute(query)
        return list(result.scalars().all())

    async def update_role(self, user_id: int, new_role: UserRole) -> Optional[User]:
        """Update user role."""
        user = await self.get_by_id(user_id)
        if user:
            user.role = new_role
        return user

    async def ban_user(self, user_id: int, reason: str) -> Optional[User]:
        """Ban a user."""
        user = await self.get_by_id(user_id)
        if user:
            user.is_banned = True
            user.ban_reason = reason
        return user

    async def unban_user(self, user_id: int) -> Optional[User]:
        """Unban a user."""
        user = await self.get_by_id(user_id)
        if user:
            user.is_banned = False
            user.ban_reason = None
        return user
