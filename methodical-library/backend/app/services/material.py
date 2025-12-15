"""
Material service for material management operations.
"""

from datetime import datetime, timezone
from typing import List, Optional, Tuple

from sqlalchemy import select, func, and_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.material import Material, MaterialType, MaterialStatus
from app.models.category import Category
from app.models.tag import Tag


class MaterialService:
    """Service for material operations."""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_by_id(
        self,
        material_id: int,
        include_relations: bool = True,
    ) -> Optional[Material]:
        """Get material by ID."""
        query = select(Material).where(Material.id == material_id)

        if include_relations:
            query = query.options(
                selectinload(Material.author),
                selectinload(Material.categories),
                selectinload(Material.tags),
                selectinload(Material.files),
            )

        result = await self.session.execute(query)
        return result.scalar_one_or_none()

    async def get_by_slug(self, slug: str) -> Optional[Material]:
        """Get material by slug."""
        query = (
            select(Material)
            .where(Material.slug == slug)
            .options(
                selectinload(Material.author),
                selectinload(Material.categories),
                selectinload(Material.tags),
                selectinload(Material.files),
            )
        )
        result = await self.session.execute(query)
        return result.scalar_one_or_none()

    async def list_materials(
        self,
        status: MaterialStatus = MaterialStatus.PUBLISHED,
        material_type: Optional[MaterialType] = None,
        category_id: Optional[int] = None,
        author_id: Optional[int] = None,
        language: Optional[str] = None,
        min_rating: Optional[float] = None,
        sort_by: str = "created_at",
        sort_order: str = "desc",
        limit: int = 20,
        offset: int = 0,
    ) -> Tuple[List[Material], int]:
        """List materials with filters."""
        query = (
            select(Material)
            .where(Material.status == status)
            .options(
                selectinload(Material.author),
                selectinload(Material.categories),
                selectinload(Material.tags),
            )
        )

        if material_type:
            query = query.where(Material.material_type == material_type)
        if category_id:
            query = query.join(Material.categories).where(Category.id == category_id)
        if author_id:
            query = query.where(Material.author_id == author_id)
        if language:
            query = query.where(Material.language == language)
        if min_rating:
            query = query.where(Material.rating_avg >= min_rating)

        # Count
        count_query = select(func.count(Material.id)).where(Material.status == status)
        if material_type:
            count_query = count_query.where(Material.material_type == material_type)
        if author_id:
            count_query = count_query.where(Material.author_id == author_id)
        total = await self.session.scalar(count_query)

        # Sort
        sort_column = getattr(Material, sort_by, Material.created_at)
        if sort_order == "desc":
            query = query.order_by(sort_column.desc())
        else:
            query = query.order_by(sort_column.asc())

        # Paginate
        query = query.offset(offset).limit(limit)

        result = await self.session.execute(query)
        materials = result.scalars().unique().all()

        return list(materials), total or 0

    async def get_popular_materials(
        self,
        limit: int = 10,
        days: int = 30,
    ) -> List[Material]:
        """Get popular materials from recent period."""
        from datetime import timedelta

        cutoff_date = datetime.now(timezone.utc) - timedelta(days=days)

        query = (
            select(Material)
            .where(
                Material.status == MaterialStatus.PUBLISHED,
                Material.published_at >= cutoff_date,
            )
            .options(selectinload(Material.author))
            .order_by((Material.views_count + Material.rating_avg * 100).desc())
            .limit(limit)
        )

        result = await self.session.execute(query)
        return list(result.scalars().all())

    async def get_recent_materials(self, limit: int = 10) -> List[Material]:
        """Get recently published materials."""
        query = (
            select(Material)
            .where(Material.status == MaterialStatus.PUBLISHED)
            .options(selectinload(Material.author))
            .order_by(Material.published_at.desc())
            .limit(limit)
        )

        result = await self.session.execute(query)
        return list(result.scalars().all())

    async def get_related_materials(
        self,
        material_id: int,
        limit: int = 6,
    ) -> List[Material]:
        """Get related materials based on categories and tags."""
        # Get the source material
        material = await self.get_by_id(material_id)
        if not material:
            return []

        category_ids = [c.id for c in material.categories]
        tag_ids = [t.id for t in material.tags]

        if not category_ids and not tag_ids:
            # Fallback to same type
            query = (
                select(Material)
                .where(
                    Material.status == MaterialStatus.PUBLISHED,
                    Material.id != material_id,
                    Material.material_type == material.material_type,
                )
                .options(selectinload(Material.author))
                .order_by(Material.rating_avg.desc())
                .limit(limit)
            )
        else:
            # Find by categories or tags
            query = (
                select(Material)
                .where(
                    Material.status == MaterialStatus.PUBLISHED,
                    Material.id != material_id,
                )
                .options(selectinload(Material.author))
            )

            if category_ids:
                query = query.join(Material.categories).where(
                    Category.id.in_(category_ids)
                )

            query = query.order_by(Material.rating_avg.desc()).limit(limit)

        result = await self.session.execute(query)
        return list(result.scalars().unique().all())

    async def increment_views(self, material_id: int) -> None:
        """Increment material view count."""
        material = await self.get_by_id(material_id, include_relations=False)
        if material:
            material.views_count += 1

    async def increment_downloads(self, material_id: int) -> None:
        """Increment material download count."""
        material = await self.get_by_id(material_id, include_relations=False)
        if material:
            material.downloads_count += 1

    async def publish_material(self, material_id: int) -> Optional[Material]:
        """Publish a material."""
        material = await self.get_by_id(material_id, include_relations=False)
        if material:
            material.status = MaterialStatus.PUBLISHED
            material.published_at = datetime.now(timezone.utc)
        return material

    async def get_statistics(self) -> dict:
        """Get overall material statistics."""
        # Total materials
        total = await self.session.scalar(
            select(func.count(Material.id))
        )

        # By status
        status_counts = {}
        for status in MaterialStatus:
            count = await self.session.scalar(
                select(func.count(Material.id)).where(Material.status == status)
            )
            status_counts[status.value] = count or 0

        # By type
        type_counts = {}
        for mtype in MaterialType:
            count = await self.session.scalar(
                select(func.count(Material.id)).where(
                    Material.material_type == mtype,
                    Material.status == MaterialStatus.PUBLISHED,
                )
            )
            type_counts[mtype.value] = count or 0

        # Total views
        total_views = await self.session.scalar(
            select(func.sum(Material.views_count)).where(
                Material.status == MaterialStatus.PUBLISHED
            )
        )

        return {
            "total_materials": total or 0,
            "by_status": status_counts,
            "by_type": type_counts,
            "total_views": total_views or 0,
        }
