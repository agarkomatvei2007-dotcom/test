"""
Categories API endpoints.
"""

from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.database import get_async_session
from app.models.user import User
from app.models.category import Category
from app.schemas.category import (
    CategoryCreate,
    CategoryUpdate,
    CategoryResponse,
    CategoryDetail,
    CategoryTree,
)
from app.schemas.common import MessageResponse
from app.api.deps import get_admin_user

router = APIRouter()


@router.get("/", response_model=List[CategoryResponse])
async def list_categories(
    parent_id: Optional[int] = None,
    include_inactive: bool = False,
    session: AsyncSession = Depends(get_async_session),
):
    """
    List categories.

    - **parent_id**: Filter by parent (None for root categories)
    - **include_inactive**: Include inactive categories (admin only)
    """
    query = select(Category).order_by(Category.sort_order, Category.name_ru)

    if parent_id is not None:
        query = query.where(Category.parent_id == parent_id)
    else:
        query = query.where(Category.parent_id.is_(None))

    if not include_inactive:
        query = query.where(Category.is_active == True)

    result = await session.execute(query)
    categories = result.scalars().all()

    return [CategoryResponse.model_validate(c) for c in categories]


@router.get("/tree", response_model=List[CategoryTree])
async def get_category_tree(
    session: AsyncSession = Depends(get_async_session),
):
    """Get full category tree structure."""
    # Get all categories
    query = (
        select(Category)
        .where(Category.is_active == True)
        .options(selectinload(Category.children))
        .order_by(Category.sort_order, Category.name_ru)
    )

    result = await session.execute(query)
    all_categories = result.scalars().unique().all()

    # Build tree from root categories
    def build_tree(categories: List[Category], depth: int = 0) -> List[CategoryTree]:
        tree = []
        for cat in categories:
            node = CategoryTree.model_validate(cat)
            node.depth = depth
            if cat.children:
                node.children = build_tree(
                    [c for c in cat.children if c.is_active],
                    depth + 1
                )
            tree.append(node)
        return tree

    root_categories = [c for c in all_categories if c.parent_id is None]
    return build_tree(root_categories)


@router.get("/featured", response_model=List[CategoryResponse])
async def get_featured_categories(
    limit: int = 10,
    session: AsyncSession = Depends(get_async_session),
):
    """Get featured categories for homepage."""
    query = (
        select(Category)
        .where(Category.is_active == True, Category.is_featured == True)
        .order_by(Category.sort_order)
        .limit(limit)
    )

    result = await session.execute(query)
    categories = result.scalars().all()

    return [CategoryResponse.model_validate(c) for c in categories]


@router.get("/{category_id}", response_model=CategoryDetail)
async def get_category(
    category_id: int,
    session: AsyncSession = Depends(get_async_session),
):
    """Get category by ID."""
    result = await session.execute(
        select(Category).where(Category.id == category_id)
    )
    category = result.scalar_one_or_none()

    if not category:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Категория не найдена",
        )

    return CategoryDetail.model_validate(category)


@router.get("/slug/{slug}", response_model=CategoryDetail)
async def get_category_by_slug(
    slug: str,
    session: AsyncSession = Depends(get_async_session),
):
    """Get category by slug."""
    result = await session.execute(
        select(Category).where(Category.slug == slug)
    )
    category = result.scalar_one_or_none()

    if not category:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Категория не найдена",
        )

    return CategoryDetail.model_validate(category)


# Admin endpoints
@router.post("/", response_model=CategoryDetail, status_code=status.HTTP_201_CREATED)
async def create_category(
    data: CategoryCreate,
    current_user: User = Depends(get_admin_user),
    session: AsyncSession = Depends(get_async_session),
):
    """Create a new category (admin only)."""
    # Check slug uniqueness
    existing = await session.execute(
        select(Category).where(Category.slug == data.slug)
    )
    if existing.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Категория с таким slug уже существует",
        )

    # Check parent exists
    if data.parent_id:
        parent = await session.execute(
            select(Category).where(Category.id == data.parent_id)
        )
        if not parent.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Родительская категория не найдена",
            )

    category = Category(**data.model_dump())
    session.add(category)
    await session.flush()
    await session.refresh(category)

    return CategoryDetail.model_validate(category)


@router.patch("/{category_id}", response_model=CategoryDetail)
async def update_category(
    category_id: int,
    data: CategoryUpdate,
    current_user: User = Depends(get_admin_user),
    session: AsyncSession = Depends(get_async_session),
):
    """Update category (admin only)."""
    result = await session.execute(
        select(Category).where(Category.id == category_id)
    )
    category = result.scalar_one_or_none()

    if not category:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Категория не найдена",
        )

    # Check slug uniqueness if changing
    if data.slug and data.slug != category.slug:
        existing = await session.execute(
            select(Category).where(
                Category.slug == data.slug,
                Category.id != category_id,
            )
        )
        if existing.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Категория с таким slug уже существует",
            )

    # Prevent circular reference
    if data.parent_id and data.parent_id == category_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Категория не может быть родителем самой себя",
        )

    update_data = data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(category, field, value)

    await session.refresh(category)

    return CategoryDetail.model_validate(category)


@router.delete("/{category_id}", response_model=MessageResponse)
async def delete_category(
    category_id: int,
    current_user: User = Depends(get_admin_user),
    session: AsyncSession = Depends(get_async_session),
):
    """Delete category (admin only)."""
    result = await session.execute(
        select(Category)
        .where(Category.id == category_id)
        .options(selectinload(Category.children))
    )
    category = result.scalar_one_or_none()

    if not category:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Категория не найдена",
        )

    if category.children:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Невозможно удалить категорию с подкатегориями",
        )

    if category.materials_count > 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Невозможно удалить категорию с материалами",
        )

    await session.delete(category)

    return MessageResponse(message="Категория удалена")
