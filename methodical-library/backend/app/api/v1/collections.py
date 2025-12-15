"""
Collections API endpoints.
"""

from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.database import get_async_session
from app.models.user import User
from app.models.collection import Collection, collection_materials
from app.models.material import Material, MaterialStatus
from app.schemas.collection import (
    CollectionCreate,
    CollectionUpdate,
    CollectionResponse,
    CollectionDetail,
    AddMaterialsToCollection,
    RemoveMaterialsFromCollection,
)
from app.schemas.material import MaterialList
from app.schemas.common import PaginatedResponse, MessageResponse
from app.api.deps import get_current_user, get_current_user_optional, PaginationDep
from app.utils.helpers import generate_unique_slug

router = APIRouter()


@router.get("/", response_model=PaginatedResponse[CollectionResponse])
async def list_collections(
    pagination: PaginationDep = Depends(),
    user_id: Optional[int] = None,
    featured: bool = False,
    session: AsyncSession = Depends(get_async_session),
):
    """List public collections."""
    query = (
        select(Collection)
        .where(Collection.is_public == True)
        .options(selectinload(Collection.user))
    )

    if user_id:
        query = query.where(Collection.user_id == user_id)

    if featured:
        query = query.where(Collection.is_featured == True)

    # Count
    count_query = select(func.count(Collection.id)).where(Collection.is_public == True)
    if user_id:
        count_query = count_query.where(Collection.user_id == user_id)
    total = await session.scalar(count_query)

    # Order and paginate
    query = query.order_by(Collection.created_at.desc())
    query = query.offset(pagination.offset).limit(pagination.limit)

    result = await session.execute(query)
    collections = result.scalars().all()

    return PaginatedResponse.create(
        items=[CollectionResponse.model_validate(c) for c in collections],
        total=total or 0,
        page=pagination.page,
        per_page=pagination.per_page,
    )


@router.get("/my", response_model=List[CollectionResponse])
async def list_my_collections(
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_async_session),
):
    """List current user's collections (including private)."""
    query = (
        select(Collection)
        .where(Collection.user_id == current_user.id)
        .order_by(Collection.created_at.desc())
    )

    result = await session.execute(query)
    collections = result.scalars().all()

    # Set user for all
    for c in collections:
        c.user = current_user

    return [CollectionResponse.model_validate(c) for c in collections]


@router.get("/{collection_id}", response_model=CollectionDetail)
async def get_collection(
    collection_id: int,
    current_user: Optional[User] = Depends(get_current_user_optional),
    session: AsyncSession = Depends(get_async_session),
):
    """Get collection details."""
    result = await session.execute(
        select(Collection)
        .where(Collection.id == collection_id)
        .options(selectinload(Collection.user))
    )
    collection = result.scalar_one_or_none()

    if not collection:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Коллекция не найдена",
        )

    # Check access
    is_owner = current_user and current_user.id == collection.user_id
    if not collection.is_public and not is_owner:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Коллекция не найдена",
        )

    # Increment views
    if not is_owner:
        collection.views_count += 1

    return CollectionDetail.model_validate(collection)


@router.get("/{collection_id}/materials", response_model=PaginatedResponse[MaterialList])
async def get_collection_materials(
    collection_id: int,
    pagination: PaginationDep = Depends(),
    current_user: Optional[User] = Depends(get_current_user_optional),
    session: AsyncSession = Depends(get_async_session),
):
    """Get materials in a collection."""
    # Check collection access
    result = await session.execute(
        select(Collection).where(Collection.id == collection_id)
    )
    collection = result.scalar_one_or_none()

    if not collection:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Коллекция не найдена",
        )

    is_owner = current_user and current_user.id == collection.user_id
    if not collection.is_public and not is_owner:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Коллекция не найдена",
        )

    # Get materials
    query = (
        select(Material)
        .join(collection_materials)
        .where(
            collection_materials.c.collection_id == collection_id,
            Material.status == MaterialStatus.PUBLISHED,
        )
        .options(
            selectinload(Material.author),
            selectinload(Material.categories),
            selectinload(Material.tags),
        )
        .order_by(collection_materials.c.sort_order)
    )

    # Count
    count_query = (
        select(func.count(Material.id))
        .select_from(Material)
        .join(collection_materials)
        .where(
            collection_materials.c.collection_id == collection_id,
            Material.status == MaterialStatus.PUBLISHED,
        )
    )
    total = await session.scalar(count_query)

    query = query.offset(pagination.offset).limit(pagination.limit)
    mat_result = await session.execute(query)
    materials = mat_result.scalars().all()

    return PaginatedResponse.create(
        items=[MaterialList.model_validate(m) for m in materials],
        total=total or 0,
        page=pagination.page,
        per_page=pagination.per_page,
    )


@router.post("/", response_model=CollectionResponse, status_code=status.HTTP_201_CREATED)
async def create_collection(
    data: CollectionCreate,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_async_session),
):
    """Create a new collection."""
    # Generate slug
    existing_slugs_result = await session.execute(select(Collection.slug))
    existing_slugs = [row[0] for row in existing_slugs_result.fetchall()]
    slug = generate_unique_slug(data.title_ru, existing_slugs)

    collection = Collection(
        user_id=current_user.id,
        title_ru=data.title_ru,
        title_kk=data.title_kk,
        description_ru=data.description_ru,
        description_kk=data.description_kk,
        is_public=data.is_public,
        slug=slug,
    )
    session.add(collection)
    await session.flush()

    # Add materials if provided
    if data.material_ids:
        for idx, material_id in enumerate(data.material_ids):
            await session.execute(
                collection_materials.insert().values(
                    collection_id=collection.id,
                    material_id=material_id,
                    sort_order=idx,
                )
            )
        collection.materials_count = len(data.material_ids)

    await session.refresh(collection)
    collection.user = current_user

    return CollectionResponse.model_validate(collection)


@router.patch("/{collection_id}", response_model=CollectionResponse)
async def update_collection(
    collection_id: int,
    data: CollectionUpdate,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_async_session),
):
    """Update collection."""
    result = await session.execute(
        select(Collection).where(Collection.id == collection_id)
    )
    collection = result.scalar_one_or_none()

    if not collection:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Коллекция не найдена",
        )

    if collection.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Нет прав на редактирование",
        )

    update_data = data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(collection, field, value)

    # Update slug if title changed
    if data.title_ru:
        existing_slugs_result = await session.execute(
            select(Collection.slug).where(Collection.id != collection_id)
        )
        existing_slugs = [row[0] for row in existing_slugs_result.fetchall()]
        collection.slug = generate_unique_slug(data.title_ru, existing_slugs)

    await session.refresh(collection)
    collection.user = current_user

    return CollectionResponse.model_validate(collection)


@router.delete("/{collection_id}", response_model=MessageResponse)
async def delete_collection(
    collection_id: int,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_async_session),
):
    """Delete collection."""
    result = await session.execute(
        select(Collection).where(Collection.id == collection_id)
    )
    collection = result.scalar_one_or_none()

    if not collection:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Коллекция не найдена",
        )

    if collection.user_id != current_user.id and not current_user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Нет прав на удаление",
        )

    await session.delete(collection)

    return MessageResponse(message="Коллекция удалена")


@router.post("/{collection_id}/materials", response_model=MessageResponse)
async def add_materials_to_collection(
    collection_id: int,
    data: AddMaterialsToCollection,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_async_session),
):
    """Add materials to collection."""
    result = await session.execute(
        select(Collection).where(Collection.id == collection_id)
    )
    collection = result.scalar_one_or_none()

    if not collection:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Коллекция не найдена",
        )

    if collection.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Нет прав на редактирование",
        )

    # Get current max sort order
    max_order_result = await session.execute(
        select(func.max(collection_materials.c.sort_order)).where(
            collection_materials.c.collection_id == collection_id
        )
    )
    max_order = max_order_result.scalar() or 0

    added = 0
    for idx, material_id in enumerate(data.material_ids):
        # Check if already in collection
        existing = await session.execute(
            select(collection_materials).where(
                collection_materials.c.collection_id == collection_id,
                collection_materials.c.material_id == material_id,
            )
        )
        if not existing.fetchone():
            await session.execute(
                collection_materials.insert().values(
                    collection_id=collection_id,
                    material_id=material_id,
                    sort_order=max_order + idx + 1,
                )
            )
            added += 1

    collection.materials_count += added

    return MessageResponse(message=f"Добавлено материалов: {added}")


@router.delete("/{collection_id}/materials", response_model=MessageResponse)
async def remove_materials_from_collection(
    collection_id: int,
    data: RemoveMaterialsFromCollection,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_async_session),
):
    """Remove materials from collection."""
    result = await session.execute(
        select(Collection).where(Collection.id == collection_id)
    )
    collection = result.scalar_one_or_none()

    if not collection:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Коллекция не найдена",
        )

    if collection.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Нет прав на редактирование",
        )

    await session.execute(
        collection_materials.delete().where(
            collection_materials.c.collection_id == collection_id,
            collection_materials.c.material_id.in_(data.material_ids),
        )
    )

    # Update count
    count_result = await session.execute(
        select(func.count()).where(
            collection_materials.c.collection_id == collection_id
        )
    )
    collection.materials_count = count_result.scalar() or 0

    return MessageResponse(message="Материалы удалены из коллекции")
