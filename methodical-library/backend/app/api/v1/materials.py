"""
Materials API endpoints.
"""

from datetime import datetime, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy import select, func, and_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.database import get_async_session
from app.models.user import User
from app.models.material import Material, MaterialType, MaterialStatus
from app.models.category import Category
from app.models.tag import Tag, material_tags
from app.models.favorite import Favorite
from app.models.rating import Rating
from app.schemas.material import (
    MaterialCreate,
    MaterialUpdate,
    MaterialResponse,
    MaterialList,
    MaterialDetail,
    MaterialStatusUpdate,
    MaterialFilter,
)
from app.schemas.common import PaginatedResponse, MessageResponse
from app.api.deps import (
    get_current_user,
    get_current_user_optional,
    get_moderator_user,
    PaginationDep,
)
from app.utils.helpers import generate_slug, generate_unique_slug

router = APIRouter()


@router.get("/", response_model=PaginatedResponse[MaterialList])
async def list_materials(
    pagination: PaginationDep = Depends(),
    material_type: Optional[MaterialType] = None,
    category_id: Optional[int] = None,
    tag_id: Optional[int] = None,
    language: Optional[str] = None,
    education_level: Optional[str] = None,
    subject: Optional[str] = None,
    min_rating: Optional[float] = Query(None, ge=0, le=5),
    sort_by: str = Query("created_at", regex="^(created_at|rating_avg|views_count|downloads_count)$"),
    current_user: Optional[User] = Depends(get_current_user_optional),
    session: AsyncSession = Depends(get_async_session),
):
    """
    List published materials with filters.

    - Supports filtering by type, category, tag, language, etc.
    - Default sort: newest first
    """
    query = (
        select(Material)
        .where(Material.status == MaterialStatus.PUBLISHED)
        .options(
            selectinload(Material.author),
            selectinload(Material.categories),
            selectinload(Material.tags),
        )
    )

    # Apply filters
    if material_type:
        query = query.where(Material.material_type == material_type)
    if category_id:
        query = query.join(Material.categories).where(Category.id == category_id)
    if tag_id:
        query = query.join(Material.tags).where(Tag.id == tag_id)
    if language:
        query = query.where(Material.language == language)
    if education_level:
        query = query.where(Material.education_level == education_level)
    if subject:
        query = query.where(Material.subject.ilike(f"%{subject}%"))
    if min_rating:
        query = query.where(Material.rating_avg >= min_rating)

    # Count total
    count_query = select(func.count(Material.id)).where(
        Material.status == MaterialStatus.PUBLISHED
    )
    if material_type:
        count_query = count_query.where(Material.material_type == material_type)
    total = await session.scalar(count_query)

    # Apply sorting
    sort_column = getattr(Material, sort_by)
    if pagination.sort_order == "desc":
        query = query.order_by(sort_column.desc())
    else:
        query = query.order_by(sort_column.asc())

    # Paginate
    query = query.offset(pagination.offset).limit(pagination.limit)

    result = await session.execute(query)
    materials = result.scalars().unique().all()

    return PaginatedResponse.create(
        items=[MaterialList.model_validate(m) for m in materials],
        total=total or 0,
        page=pagination.page,
        per_page=pagination.per_page,
    )


@router.get("/my", response_model=PaginatedResponse[MaterialList])
async def list_my_materials(
    pagination: PaginationDep = Depends(),
    status_filter: Optional[MaterialStatus] = Query(None, alias="status"),
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_async_session),
):
    """List current user's materials (all statuses)."""
    query = (
        select(Material)
        .where(Material.author_id == current_user.id)
        .options(
            selectinload(Material.categories),
            selectinload(Material.tags),
        )
    )

    if status_filter:
        query = query.where(Material.status == status_filter)

    # Count
    count_query = select(func.count(Material.id)).where(
        Material.author_id == current_user.id
    )
    if status_filter:
        count_query = count_query.where(Material.status == status_filter)
    total = await session.scalar(count_query)

    # Order and paginate
    query = query.order_by(Material.created_at.desc())
    query = query.offset(pagination.offset).limit(pagination.limit)

    result = await session.execute(query)
    materials = result.scalars().unique().all()

    # Set author for all
    for m in materials:
        m.author = current_user

    return PaginatedResponse.create(
        items=[MaterialList.model_validate(m) for m in materials],
        total=total or 0,
        page=pagination.page,
        per_page=pagination.per_page,
    )


@router.get("/{material_id}", response_model=MaterialDetail)
async def get_material(
    material_id: int,
    current_user: Optional[User] = Depends(get_current_user_optional),
    session: AsyncSession = Depends(get_async_session),
):
    """Get material details by ID."""
    query = (
        select(Material)
        .where(Material.id == material_id)
        .options(
            selectinload(Material.author),
            selectinload(Material.categories),
            selectinload(Material.tags),
            selectinload(Material.files),
        )
    )

    result = await session.execute(query)
    material = result.scalar_one_or_none()

    if not material:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Материал не найден",
        )

    # Check access
    is_owner = current_user and current_user.id == material.author_id
    is_moderator = current_user and current_user.is_moderator

    if material.status != MaterialStatus.PUBLISHED and not is_owner and not is_moderator:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Материал не найден",
        )

    # Increment view count (could be moved to async task)
    if material.status == MaterialStatus.PUBLISHED:
        material.views_count += 1

    # Get user interaction data
    response = MaterialDetail.model_validate(material)

    if current_user:
        # Check if favorited
        fav_result = await session.execute(
            select(Favorite).where(
                Favorite.user_id == current_user.id,
                Favorite.material_id == material_id,
            )
        )
        response.is_favorited = fav_result.scalar_one_or_none() is not None

        # Get user's rating
        rating_result = await session.execute(
            select(Rating.rating).where(
                Rating.user_id == current_user.id,
                Rating.material_id == material_id,
            )
        )
        user_rating = rating_result.scalar_one_or_none()
        response.user_rating = user_rating

    return response


@router.get("/slug/{slug}", response_model=MaterialDetail)
async def get_material_by_slug(
    slug: str,
    current_user: Optional[User] = Depends(get_current_user_optional),
    session: AsyncSession = Depends(get_async_session),
):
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

    result = await session.execute(query)
    material = result.scalar_one_or_none()

    if not material:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Материал не найден",
        )

    # Same access check as get_material
    is_owner = current_user and current_user.id == material.author_id
    is_moderator = current_user and current_user.is_moderator

    if material.status != MaterialStatus.PUBLISHED and not is_owner and not is_moderator:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Материал не найден",
        )

    return MaterialDetail.model_validate(material)


@router.post("/", response_model=MaterialResponse, status_code=status.HTTP_201_CREATED)
async def create_material(
    data: MaterialCreate,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_async_session),
):
    """Create a new material."""
    # Generate unique slug
    existing_slugs_result = await session.execute(select(Material.slug))
    existing_slugs = [row[0] for row in existing_slugs_result.fetchall()]
    slug = generate_unique_slug(data.title_ru, existing_slugs)

    # Create material
    material = Material(
        author_id=current_user.id,
        title_ru=data.title_ru,
        title_kk=data.title_kk,
        description_ru=data.description_ru,
        description_kk=data.description_kk,
        material_type=data.material_type,
        language=data.language,
        education_level=data.education_level,
        subject=data.subject,
        grade=data.grade,
        external_video_url=data.external_video_url,
        slug=slug,
        status=MaterialStatus.DRAFT,
    )

    # Extract video info if external URL provided
    if data.external_video_url:
        from app.utils.helpers import extract_video_id
        video_info = extract_video_id(data.external_video_url)
        if video_info:
            material.external_video_platform = video_info[0]
            material.external_video_id = video_info[1]

    session.add(material)
    await session.flush()

    # Add categories
    if data.category_ids:
        cat_result = await session.execute(
            select(Category).where(Category.id.in_(data.category_ids))
        )
        categories = cat_result.scalars().all()
        material.categories = list(categories)

    # Add/create tags
    if data.tag_names:
        for tag_name in data.tag_names:
            # Find or create tag
            tag_result = await session.execute(
                select(Tag).where(Tag.name_ru == tag_name)
            )
            tag = tag_result.scalar_one_or_none()

            if not tag:
                tag = Tag(
                    name_ru=tag_name,
                    slug=generate_slug(tag_name),
                )
                session.add(tag)
                await session.flush()

            material.tags.append(tag)
            tag.usage_count += 1

    await session.refresh(material)
    material.author = current_user

    return material


@router.patch("/{material_id}", response_model=MaterialResponse)
async def update_material(
    material_id: int,
    data: MaterialUpdate,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_async_session),
):
    """Update material (owner or moderator only)."""
    result = await session.execute(
        select(Material)
        .where(Material.id == material_id)
        .options(selectinload(Material.categories), selectinload(Material.tags))
    )
    material = result.scalar_one_or_none()

    if not material:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Материал не найден",
        )

    # Check permission
    if material.author_id != current_user.id and not current_user.is_moderator:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Нет прав на редактирование",
        )

    # Update fields
    update_data = data.model_dump(exclude_unset=True, exclude={"category_ids", "tag_names", "status"})
    for field, value in update_data.items():
        setattr(material, field, value)

    # Update slug if title changed
    if data.title_ru:
        existing_slugs_result = await session.execute(
            select(Material.slug).where(Material.id != material_id)
        )
        existing_slugs = [row[0] for row in existing_slugs_result.fetchall()]
        material.slug = generate_unique_slug(data.title_ru, existing_slugs)

    # Update categories
    if data.category_ids is not None:
        cat_result = await session.execute(
            select(Category).where(Category.id.in_(data.category_ids))
        )
        material.categories = list(cat_result.scalars().all())

    # Update tags
    if data.tag_names is not None:
        # Remove old tags
        material.tags = []

        for tag_name in data.tag_names:
            tag_result = await session.execute(
                select(Tag).where(Tag.name_ru == tag_name)
            )
            tag = tag_result.scalar_one_or_none()

            if not tag:
                tag = Tag(name_ru=tag_name, slug=generate_slug(tag_name))
                session.add(tag)
                await session.flush()

            material.tags.append(tag)

    await session.refresh(material)

    return material


@router.delete("/{material_id}", response_model=MessageResponse)
async def delete_material(
    material_id: int,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_async_session),
):
    """Delete material (owner or admin only)."""
    result = await session.execute(
        select(Material).where(Material.id == material_id)
    )
    material = result.scalar_one_or_none()

    if not material:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Материал не найден",
        )

    if material.author_id != current_user.id and not current_user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Нет прав на удаление",
        )

    # TODO: Delete files from storage

    await session.delete(material)

    return MessageResponse(message="Материал удалён")


@router.post("/{material_id}/submit", response_model=MaterialResponse)
async def submit_for_review(
    material_id: int,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_async_session),
):
    """Submit material for moderation review."""
    result = await session.execute(
        select(Material).where(Material.id == material_id)
    )
    material = result.scalar_one_or_none()

    if not material:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Материал не найден",
        )

    if material.author_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Нет прав",
        )

    if material.status not in (MaterialStatus.DRAFT, MaterialStatus.REJECTED):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Материал не может быть отправлен на модерацию",
        )

    # Authors can publish directly
    if current_user.can_publish:
        material.status = MaterialStatus.PUBLISHED
        material.published_at = datetime.now(timezone.utc)
    else:
        material.status = MaterialStatus.PENDING

    return material


@router.post("/{material_id}/favorite", response_model=MessageResponse)
async def toggle_favorite(
    material_id: int,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_async_session),
):
    """Add or remove material from favorites."""
    # Check material exists
    mat_result = await session.execute(
        select(Material).where(Material.id == material_id)
    )
    material = mat_result.scalar_one_or_none()

    if not material or material.status != MaterialStatus.PUBLISHED:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Материал не найден",
        )

    # Check if already favorited
    fav_result = await session.execute(
        select(Favorite).where(
            Favorite.user_id == current_user.id,
            Favorite.material_id == material_id,
        )
    )
    favorite = fav_result.scalar_one_or_none()

    if favorite:
        await session.delete(favorite)
        material.favorites_count = max(0, material.favorites_count - 1)
        return MessageResponse(message="Удалено из избранного")
    else:
        new_favorite = Favorite(user_id=current_user.id, material_id=material_id)
        session.add(new_favorite)
        material.favorites_count += 1
        return MessageResponse(message="Добавлено в избранное")


# Moderation endpoints
@router.get("/moderation/pending", response_model=PaginatedResponse[MaterialList])
async def list_pending_materials(
    pagination: PaginationDep = Depends(),
    current_user: User = Depends(get_moderator_user),
    session: AsyncSession = Depends(get_async_session),
):
    """List materials pending moderation."""
    query = (
        select(Material)
        .where(Material.status == MaterialStatus.PENDING)
        .options(
            selectinload(Material.author),
            selectinload(Material.categories),
        )
        .order_by(Material.created_at.asc())
    )

    count_query = select(func.count(Material.id)).where(
        Material.status == MaterialStatus.PENDING
    )
    total = await session.scalar(count_query)

    query = query.offset(pagination.offset).limit(pagination.limit)
    result = await session.execute(query)
    materials = result.scalars().unique().all()

    return PaginatedResponse.create(
        items=[MaterialList.model_validate(m) for m in materials],
        total=total or 0,
        page=pagination.page,
        per_page=pagination.per_page,
    )


@router.post("/{material_id}/moderate", response_model=MaterialResponse)
async def moderate_material(
    material_id: int,
    data: MaterialStatusUpdate,
    current_user: User = Depends(get_moderator_user),
    session: AsyncSession = Depends(get_async_session),
):
    """Approve or reject material."""
    result = await session.execute(
        select(Material).where(Material.id == material_id)
    )
    material = result.scalar_one_or_none()

    if not material:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Материал не найден",
        )

    if data.status not in (MaterialStatus.PUBLISHED, MaterialStatus.REJECTED):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Недопустимый статус",
        )

    material.status = data.status
    material.moderation_comment = data.moderation_comment
    material.moderated_by = current_user.id
    material.moderated_at = datetime.now(timezone.utc)

    if data.status == MaterialStatus.PUBLISHED:
        material.published_at = datetime.now(timezone.utc)

    # TODO: Send notification to author

    return material
