"""
Tags API endpoints.
"""

from typing import List

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_async_session
from app.models.tag import Tag
from app.schemas.tag import TagResponse, TagCreate, PopularTag
from app.schemas.common import PaginatedResponse
from app.api.deps import get_admin_user, PaginationDep

router = APIRouter()


@router.get("/", response_model=PaginatedResponse[TagResponse])
async def list_tags(
    pagination: PaginationDep = Depends(),
    search: str = Query(None, min_length=2),
    session: AsyncSession = Depends(get_async_session),
):
    """List all tags with optional search."""
    query = select(Tag)

    if search:
        query = query.where(
            (Tag.name_ru.ilike(f"%{search}%")) | (Tag.name_kk.ilike(f"%{search}%"))
        )

    # Count
    count_query = select(func.count(Tag.id))
    if search:
        count_query = count_query.where(
            (Tag.name_ru.ilike(f"%{search}%")) | (Tag.name_kk.ilike(f"%{search}%"))
        )
    total = await session.scalar(count_query)

    # Order by usage
    query = query.order_by(Tag.usage_count.desc())
    query = query.offset(pagination.offset).limit(pagination.limit)

    result = await session.execute(query)
    tags = result.scalars().all()

    return PaginatedResponse.create(
        items=[TagResponse.model_validate(t) for t in tags],
        total=total or 0,
        page=pagination.page,
        per_page=pagination.per_page,
    )


@router.get("/popular", response_model=List[PopularTag])
async def get_popular_tags(
    limit: int = Query(20, ge=1, le=100),
    session: AsyncSession = Depends(get_async_session),
):
    """Get most popular tags."""
    query = (
        select(Tag)
        .where(Tag.usage_count > 0)
        .order_by(Tag.usage_count.desc())
        .limit(limit)
    )

    result = await session.execute(query)
    tags = result.scalars().all()

    return [PopularTag.model_validate(t) for t in tags]


@router.get("/autocomplete", response_model=List[TagResponse])
async def autocomplete_tags(
    q: str = Query(..., min_length=1, max_length=100),
    limit: int = Query(10, ge=1, le=50),
    session: AsyncSession = Depends(get_async_session),
):
    """Autocomplete tags for input fields."""
    query = (
        select(Tag)
        .where(
            (Tag.name_ru.ilike(f"{q}%")) | (Tag.name_kk.ilike(f"{q}%"))
        )
        .order_by(Tag.usage_count.desc())
        .limit(limit)
    )

    result = await session.execute(query)
    tags = result.scalars().all()

    return [TagResponse.model_validate(t) for t in tags]


@router.get("/{tag_id}", response_model=TagResponse)
async def get_tag(
    tag_id: int,
    session: AsyncSession = Depends(get_async_session),
):
    """Get tag by ID."""
    result = await session.execute(select(Tag).where(Tag.id == tag_id))
    tag = result.scalar_one_or_none()

    if not tag:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Тег не найден",
        )

    return TagResponse.model_validate(tag)


@router.get("/slug/{slug}", response_model=TagResponse)
async def get_tag_by_slug(
    slug: str,
    session: AsyncSession = Depends(get_async_session),
):
    """Get tag by slug."""
    result = await session.execute(select(Tag).where(Tag.slug == slug))
    tag = result.scalar_one_or_none()

    if not tag:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Тег не найден",
        )

    return TagResponse.model_validate(tag)


# Admin endpoints
@router.post("/", response_model=TagResponse, status_code=status.HTTP_201_CREATED)
async def create_tag(
    data: TagCreate,
    current_user=Depends(get_admin_user),
    session: AsyncSession = Depends(get_async_session),
):
    """Create a new tag (admin only)."""
    from app.utils.helpers import generate_slug

    # Check if exists
    existing = await session.execute(
        select(Tag).where(Tag.name_ru == data.name_ru)
    )
    if existing.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Тег с таким названием уже существует",
        )

    tag = Tag(
        name_ru=data.name_ru,
        name_kk=data.name_kk,
        slug=generate_slug(data.name_ru),
    )
    session.add(tag)
    await session.flush()
    await session.refresh(tag)

    return TagResponse.model_validate(tag)


@router.delete("/{tag_id}")
async def delete_tag(
    tag_id: int,
    current_user=Depends(get_admin_user),
    session: AsyncSession = Depends(get_async_session),
):
    """Delete tag (admin only)."""
    result = await session.execute(select(Tag).where(Tag.id == tag_id))
    tag = result.scalar_one_or_none()

    if not tag:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Тег не найден",
        )

    await session.delete(tag)

    return {"message": "Тег удалён"}
