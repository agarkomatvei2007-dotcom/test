"""
User API endpoints.
"""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_async_session
from app.models.user import User, UserRole
from app.models.material import Material, MaterialStatus
from app.schemas.user import (
    UserResponse,
    UserProfile,
    UserUpdate,
    ChangePasswordRequest,
    UserListItem,
)
from app.schemas.common import PaginatedResponse, MessageResponse
from app.api.deps import (
    get_current_user,
    get_admin_user,
    PaginationDep,
)
from app.utils.security import verify_password, get_password_hash

router = APIRouter()


@router.get("/me", response_model=UserProfile)
async def get_my_profile(
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_async_session),
):
    """Get current user's full profile."""
    # Count materials
    materials_count = await session.scalar(
        select(func.count(Material.id)).where(Material.author_id == current_user.id)
    )

    # Count collections
    from app.models.collection import Collection
    collections_count = await session.scalar(
        select(func.count(Collection.id)).where(Collection.user_id == current_user.id)
    )

    profile_data = UserProfile.model_validate(current_user)
    profile_data.materials_count = materials_count
    profile_data.collections_count = collections_count

    return profile_data


@router.patch("/me", response_model=UserProfile)
async def update_my_profile(
    data: UserUpdate,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_async_session),
):
    """Update current user's profile."""
    update_data = data.model_dump(exclude_unset=True)

    for field, value in update_data.items():
        setattr(current_user, field, value)

    await session.flush()
    await session.refresh(current_user)

    return current_user


@router.post("/me/change-password", response_model=MessageResponse)
async def change_password(
    data: ChangePasswordRequest,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_async_session),
):
    """Change current user's password."""
    if not current_user.password_hash:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Невозможно сменить пароль для аккаунта Google",
        )

    if not verify_password(data.current_password, current_user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Неверный текущий пароль",
        )

    if data.new_password != data.new_password_confirm:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Новые пароли не совпадают",
        )

    current_user.password_hash = get_password_hash(data.new_password)

    return MessageResponse(message="Пароль успешно изменён")


@router.get("/{user_id}", response_model=UserProfile)
async def get_user_profile(
    user_id: int,
    session: AsyncSession = Depends(get_async_session),
):
    """Get user's public profile by ID."""
    result = await session.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Пользователь не найден",
        )

    if not user.is_active or user.is_banned:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Пользователь не найден",
        )

    # Count published materials
    materials_count = await session.scalar(
        select(func.count(Material.id)).where(
            Material.author_id == user.id,
            Material.status == MaterialStatus.PUBLISHED,
        )
    )

    profile_data = UserProfile.model_validate(user)
    profile_data.materials_count = materials_count

    return profile_data


@router.get("/{user_id}/materials")
async def get_user_materials(
    user_id: int,
    pagination: PaginationDep = Depends(),
    material_type: Optional[str] = None,
    session: AsyncSession = Depends(get_async_session),
):
    """Get user's published materials."""
    # Verify user exists
    result = await session.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()

    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Пользователь не найден",
        )

    # Build query
    query = select(Material).where(
        Material.author_id == user_id,
        Material.status == MaterialStatus.PUBLISHED,
    )

    if material_type:
        query = query.where(Material.material_type == material_type)

    # Count total
    count_query = select(func.count()).select_from(query.subquery())
    total = await session.scalar(count_query)

    # Get materials
    query = query.order_by(Material.created_at.desc())
    query = query.offset(pagination.offset).limit(pagination.limit)

    result = await session.execute(query)
    materials = result.scalars().all()

    from app.schemas.material import MaterialResponse

    return PaginatedResponse.create(
        items=[MaterialResponse.model_validate(m) for m in materials],
        total=total,
        page=pagination.page,
        per_page=pagination.per_page,
    )


# Admin endpoints
@router.get("/", response_model=PaginatedResponse[UserListItem])
async def list_users(
    pagination: PaginationDep = Depends(),
    role: Optional[UserRole] = None,
    search: Optional[str] = Query(None, min_length=2),
    is_active: Optional[bool] = None,
    is_banned: Optional[bool] = None,
    current_user: User = Depends(get_admin_user),
    session: AsyncSession = Depends(get_async_session),
):
    """List all users (admin only)."""
    query = select(User)

    if role:
        query = query.where(User.role == role)
    if search:
        query = query.where(
            (User.username.ilike(f"%{search}%"))
            | (User.email.ilike(f"%{search}%"))
            | (User.full_name.ilike(f"%{search}%"))
        )
    if is_active is not None:
        query = query.where(User.is_active == is_active)
    if is_banned is not None:
        query = query.where(User.is_banned == is_banned)

    # Count
    count_query = select(func.count()).select_from(query.subquery())
    total = await session.scalar(count_query)

    # Get users
    query = query.order_by(User.created_at.desc())
    query = query.offset(pagination.offset).limit(pagination.limit)

    result = await session.execute(query)
    users = result.scalars().all()

    return PaginatedResponse.create(
        items=[UserListItem.model_validate(u) for u in users],
        total=total,
        page=pagination.page,
        per_page=pagination.per_page,
    )


@router.patch("/{user_id}/role", response_model=UserResponse)
async def update_user_role(
    user_id: int,
    role: UserRole,
    current_user: User = Depends(get_admin_user),
    session: AsyncSession = Depends(get_async_session),
):
    """Update user's role (admin only)."""
    result = await session.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Пользователь не найден",
        )

    if user.id == current_user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Невозможно изменить свою роль",
        )

    user.role = role

    return user


@router.post("/{user_id}/ban", response_model=MessageResponse)
async def ban_user(
    user_id: int,
    reason: str = Query(..., min_length=10),
    current_user: User = Depends(get_admin_user),
    session: AsyncSession = Depends(get_async_session),
):
    """Ban a user (admin only)."""
    result = await session.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Пользователь не найден",
        )

    if user.id == current_user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Невозможно заблокировать себя",
        )

    if user.role == UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Невозможно заблокировать администратора",
        )

    user.is_banned = True
    user.ban_reason = reason

    return MessageResponse(message=f"Пользователь {user.username} заблокирован")


@router.post("/{user_id}/unban", response_model=MessageResponse)
async def unban_user(
    user_id: int,
    current_user: User = Depends(get_admin_user),
    session: AsyncSession = Depends(get_async_session),
):
    """Unban a user (admin only)."""
    result = await session.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Пользователь не найден",
        )

    user.is_banned = False
    user.ban_reason = None

    return MessageResponse(message=f"Пользователь {user.username} разблокирован")
