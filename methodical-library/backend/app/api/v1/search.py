"""
Search API endpoints.
"""

from typing import Optional, List

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select, func, or_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.database import get_async_session
from app.models.material import Material, MaterialType, MaterialStatus
from app.models.category import Category
from app.models.tag import Tag
from app.schemas.material import MaterialList
from app.schemas.category import CategoryResponse
from app.schemas.tag import TagResponse
from app.schemas.common import SearchResult
from app.api.deps import PaginationDep

router = APIRouter()


@router.get("/", response_model=SearchResult[MaterialList])
async def search_materials(
    q: str = Query(..., min_length=2, max_length=500, description="Поисковый запрос"),
    material_type: Optional[MaterialType] = None,
    category_id: Optional[int] = None,
    language: Optional[str] = None,
    education_level: Optional[str] = None,
    min_rating: Optional[float] = Query(None, ge=0, le=5),
    pagination: PaginationDep = Depends(),
    session: AsyncSession = Depends(get_async_session),
):
    """
    Full-text search for materials.

    Searches in titles and descriptions in both Russian and Kazakh.
    """
    # Build base query
    query = (
        select(Material)
        .where(Material.status == MaterialStatus.PUBLISHED)
        .options(
            selectinload(Material.author),
            selectinload(Material.categories),
            selectinload(Material.tags),
        )
    )

    # Text search - simple ILIKE for now
    # In production, use Meilisearch or PostgreSQL full-text search
    search_filter = or_(
        Material.title_ru.ilike(f"%{q}%"),
        Material.title_kk.ilike(f"%{q}%"),
        Material.description_ru.ilike(f"%{q}%"),
        Material.description_kk.ilike(f"%{q}%"),
    )
    query = query.where(search_filter)

    # Apply filters
    if material_type:
        query = query.where(Material.material_type == material_type)
    if category_id:
        query = query.join(Material.categories).where(Category.id == category_id)
    if language:
        query = query.where(Material.language == language)
    if education_level:
        query = query.where(Material.education_level == education_level)
    if min_rating:
        query = query.where(Material.rating_avg >= min_rating)

    # Count total
    count_query = (
        select(func.count(Material.id))
        .where(Material.status == MaterialStatus.PUBLISHED)
        .where(search_filter)
    )
    total = await session.scalar(count_query)

    # Sort by relevance (views + rating as proxy)
    query = query.order_by(
        (Material.views_count + Material.rating_avg * 100).desc()
    )

    # Paginate
    query = query.offset(pagination.offset).limit(pagination.limit)

    result = await session.execute(query)
    materials = result.scalars().unique().all()

    # Build facets (simplified)
    facets = await _get_search_facets(session, q)

    pages = (total + pagination.per_page - 1) // pagination.per_page if pagination.per_page > 0 else 0

    return SearchResult(
        items=[MaterialList.model_validate(m) for m in materials],
        total=total or 0,
        query=q,
        filters={
            "material_type": material_type.value if material_type else None,
            "category_id": category_id,
            "language": language,
        },
        facets=facets,
        page=pagination.page,
        per_page=pagination.per_page,
        pages=pages,
    )


async def _get_search_facets(session: AsyncSession, query: str) -> dict:
    """Get facets for search results."""
    # Material type counts
    type_counts = {}
    for mt in MaterialType:
        count = await session.scalar(
            select(func.count(Material.id)).where(
                Material.status == MaterialStatus.PUBLISHED,
                Material.material_type == mt,
                or_(
                    Material.title_ru.ilike(f"%{query}%"),
                    Material.description_ru.ilike(f"%{query}%"),
                ),
            )
        )
        if count:
            type_counts[mt.value] = count

    return {
        "material_types": type_counts,
    }


@router.get("/suggestions", response_model=List[str])
async def get_search_suggestions(
    q: str = Query(..., min_length=2, max_length=100),
    limit: int = Query(10, ge=1, le=20),
    session: AsyncSession = Depends(get_async_session),
):
    """Get search suggestions based on material titles."""
    query = (
        select(Material.title_ru)
        .where(
            Material.status == MaterialStatus.PUBLISHED,
            Material.title_ru.ilike(f"%{q}%"),
        )
        .distinct()
        .limit(limit)
    )

    result = await session.execute(query)
    titles = [row[0] for row in result.fetchall()]

    return titles


@router.get("/popular", response_model=List[str])
async def get_popular_searches(
    limit: int = Query(10, ge=1, le=20),
    session: AsyncSession = Depends(get_async_session),
):
    """Get popular search terms."""
    # In production, this would come from search logs
    # For now, return popular tags
    query = (
        select(Tag.name_ru)
        .where(Tag.usage_count > 0)
        .order_by(Tag.usage_count.desc())
        .limit(limit)
    )

    result = await session.execute(query)
    return [row[0] for row in result.fetchall()]


@router.get("/categories", response_model=List[CategoryResponse])
async def search_categories(
    q: str = Query(..., min_length=2, max_length=100),
    limit: int = Query(10, ge=1, le=50),
    session: AsyncSession = Depends(get_async_session),
):
    """Search categories."""
    query = (
        select(Category)
        .where(
            Category.is_active == True,
            or_(
                Category.name_ru.ilike(f"%{q}%"),
                Category.name_kk.ilike(f"%{q}%"),
            ),
        )
        .order_by(Category.materials_count.desc())
        .limit(limit)
    )

    result = await session.execute(query)
    categories = result.scalars().all()

    return [CategoryResponse.model_validate(c) for c in categories]


@router.get("/tags", response_model=List[TagResponse])
async def search_tags(
    q: str = Query(..., min_length=1, max_length=100),
    limit: int = Query(10, ge=1, le=50),
    session: AsyncSession = Depends(get_async_session),
):
    """Search tags."""
    query = (
        select(Tag)
        .where(
            or_(
                Tag.name_ru.ilike(f"%{q}%"),
                Tag.name_kk.ilike(f"%{q}%"),
            )
        )
        .order_by(Tag.usage_count.desc())
        .limit(limit)
    )

    result = await session.execute(query)
    tags = result.scalars().all()

    return [TagResponse.model_validate(t) for t in tags]
