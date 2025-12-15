"""
Ratings API endpoints.
"""

from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.database import get_async_session
from app.models.user import User
from app.models.material import Material, MaterialStatus
from app.models.rating import Rating
from app.schemas.rating import (
    RatingCreate,
    RatingUpdate,
    RatingResponse,
    RatingStats,
)
from app.schemas.common import PaginatedResponse, MessageResponse
from app.api.deps import get_current_user, PaginationDep

router = APIRouter()


@router.get("/material/{material_id}", response_model=PaginatedResponse[RatingResponse])
async def get_material_ratings(
    material_id: int,
    pagination: PaginationDep = Depends(),
    session: AsyncSession = Depends(get_async_session),
):
    """Get ratings for a material."""
    # Check material exists and is published
    mat_result = await session.execute(
        select(Material).where(Material.id == material_id)
    )
    material = mat_result.scalar_one_or_none()

    if not material or material.status != MaterialStatus.PUBLISHED:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Материал не найден",
        )

    # Get ratings
    query = (
        select(Rating)
        .where(Rating.material_id == material_id, Rating.is_approved == True)
        .options(selectinload(Rating.user))
        .order_by(Rating.created_at.desc())
    )

    # Count
    count_query = select(func.count(Rating.id)).where(
        Rating.material_id == material_id, Rating.is_approved == True
    )
    total = await session.scalar(count_query)

    query = query.offset(pagination.offset).limit(pagination.limit)
    result = await session.execute(query)
    ratings = result.scalars().all()

    return PaginatedResponse.create(
        items=[RatingResponse.model_validate(r) for r in ratings],
        total=total or 0,
        page=pagination.page,
        per_page=pagination.per_page,
    )


@router.get("/material/{material_id}/stats", response_model=RatingStats)
async def get_material_rating_stats(
    material_id: int,
    session: AsyncSession = Depends(get_async_session),
):
    """Get rating statistics for a material."""
    # Get distribution
    query = (
        select(Rating.rating, func.count(Rating.id))
        .where(Rating.material_id == material_id, Rating.is_approved == True)
        .group_by(Rating.rating)
    )

    result = await session.execute(query)
    distribution = {1: 0, 2: 0, 3: 0, 4: 0, 5: 0}
    total_count = 0
    total_sum = 0

    for rating, count in result.fetchall():
        distribution[rating] = count
        total_count += count
        total_sum += rating * count

    average = total_sum / total_count if total_count > 0 else 0

    return RatingStats(
        average=round(average, 2),
        count=total_count,
        distribution=distribution,
    )


@router.post("/material/{material_id}", response_model=RatingResponse, status_code=status.HTTP_201_CREATED)
async def create_rating(
    material_id: int,
    data: RatingCreate,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_async_session),
):
    """Rate a material."""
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

    # Can't rate own material
    if material.author_id == current_user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Нельзя оценить свой материал",
        )

    # Check if already rated
    existing = await session.execute(
        select(Rating).where(
            Rating.material_id == material_id,
            Rating.user_id == current_user.id,
        )
    )
    if existing.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Вы уже оценили этот материал",
        )

    # Create rating
    rating = Rating(
        material_id=material_id,
        user_id=current_user.id,
        rating=data.rating,
        review=data.review,
    )
    session.add(rating)

    # Update material stats
    material.rating_count += 1
    # Recalculate average
    new_avg = (
        (material.rating_avg * (material.rating_count - 1)) + data.rating
    ) / material.rating_count
    material.rating_avg = round(new_avg, 2)

    await session.flush()
    await session.refresh(rating)
    rating.user = current_user

    return RatingResponse.model_validate(rating)


@router.patch("/material/{material_id}", response_model=RatingResponse)
async def update_rating(
    material_id: int,
    data: RatingUpdate,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_async_session),
):
    """Update your rating for a material."""
    result = await session.execute(
        select(Rating)
        .where(
            Rating.material_id == material_id,
            Rating.user_id == current_user.id,
        )
        .options(selectinload(Rating.user))
    )
    rating = result.scalar_one_or_none()

    if not rating:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Рейтинг не найден",
        )

    # Update material average if rating changed
    if data.rating and data.rating != rating.rating:
        mat_result = await session.execute(
            select(Material).where(Material.id == material_id)
        )
        material = mat_result.scalar_one()

        # Remove old rating from average, add new
        total = material.rating_avg * material.rating_count
        total = total - rating.rating + data.rating
        material.rating_avg = round(total / material.rating_count, 2)

        rating.rating = data.rating

    if data.review is not None:
        rating.review = data.review

    await session.refresh(rating)

    return RatingResponse.model_validate(rating)


@router.delete("/material/{material_id}", response_model=MessageResponse)
async def delete_rating(
    material_id: int,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_async_session),
):
    """Delete your rating for a material."""
    result = await session.execute(
        select(Rating).where(
            Rating.material_id == material_id,
            Rating.user_id == current_user.id,
        )
    )
    rating = result.scalar_one_or_none()

    if not rating:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Рейтинг не найден",
        )

    # Update material stats
    mat_result = await session.execute(
        select(Material).where(Material.id == material_id)
    )
    material = mat_result.scalar_one()

    if material.rating_count > 1:
        total = material.rating_avg * material.rating_count - rating.rating
        material.rating_avg = round(total / (material.rating_count - 1), 2)
    else:
        material.rating_avg = 0

    material.rating_count -= 1

    await session.delete(rating)

    return MessageResponse(message="Рейтинг удалён")
