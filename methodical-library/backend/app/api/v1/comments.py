"""
Comments API endpoints.
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.database import get_async_session
from app.models.user import User
from app.models.material import Material, MaterialStatus
from app.models.comment import Comment
from app.schemas.comment import (
    CommentCreate,
    CommentUpdate,
    CommentResponse,
    CommentWithReplies,
    CommentThread,
)
from app.schemas.common import PaginatedResponse, MessageResponse
from app.api.deps import get_current_user, get_moderator_user, PaginationDep

router = APIRouter()


@router.get("/material/{material_id}", response_model=CommentThread)
async def get_material_comments(
    material_id: int,
    page: int = 1,
    per_page: int = 20,
    session: AsyncSession = Depends(get_async_session),
):
    """Get comments for a material (threaded)."""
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

    # Get root comments (no parent)
    query = (
        select(Comment)
        .where(
            Comment.material_id == material_id,
            Comment.parent_id.is_(None),
            Comment.is_deleted == False,
            Comment.is_approved == True,
        )
        .options(
            selectinload(Comment.user),
            selectinload(Comment.replies).selectinload(Comment.user),
        )
        .order_by(Comment.created_at.desc())
    )

    # Count total root comments
    count_query = select(func.count(Comment.id)).where(
        Comment.material_id == material_id,
        Comment.parent_id.is_(None),
        Comment.is_deleted == False,
    )
    total = await session.scalar(count_query)

    # Paginate
    offset = (page - 1) * per_page
    query = query.offset(offset).limit(per_page)

    result = await session.execute(query)
    comments = result.scalars().unique().all()

    # Build threaded response
    def build_comment_tree(comment: Comment) -> CommentWithReplies:
        response = CommentWithReplies.model_validate(comment)
        response.replies_count = len(comment.replies) if comment.replies else 0
        if comment.replies:
            response.replies = [
                build_comment_tree(r)
                for r in comment.replies
                if not r.is_deleted and r.is_approved
            ]
        return response

    threaded_comments = [build_comment_tree(c) for c in comments]

    return CommentThread(
        comments=threaded_comments,
        total_count=total or 0,
        has_more=(offset + per_page) < (total or 0),
    )


@router.post("/material/{material_id}", response_model=CommentResponse, status_code=status.HTTP_201_CREATED)
async def create_comment(
    material_id: int,
    data: CommentCreate,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_async_session),
):
    """Create a comment on a material."""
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

    # Check parent comment if reply
    if data.parent_id:
        parent_result = await session.execute(
            select(Comment).where(
                Comment.id == data.parent_id,
                Comment.material_id == material_id,
            )
        )
        parent = parent_result.scalar_one_or_none()
        if not parent:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Родительский комментарий не найден",
            )

    # Create comment
    comment = Comment(
        material_id=material_id,
        user_id=current_user.id,
        parent_id=data.parent_id,
        content=data.content,
    )
    session.add(comment)
    await session.flush()
    await session.refresh(comment)

    comment.user = current_user

    return CommentResponse.model_validate(comment)


@router.patch("/{comment_id}", response_model=CommentResponse)
async def update_comment(
    comment_id: int,
    data: CommentUpdate,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_async_session),
):
    """Update your comment."""
    result = await session.execute(
        select(Comment)
        .where(Comment.id == comment_id)
        .options(selectinload(Comment.user))
    )
    comment = result.scalar_one_or_none()

    if not comment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Комментарий не найден",
        )

    if comment.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Нет прав на редактирование",
        )

    if comment.is_deleted:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Комментарий удалён",
        )

    comment.content = data.content
    comment.is_edited = True

    await session.refresh(comment)

    return CommentResponse.model_validate(comment)


@router.delete("/{comment_id}", response_model=MessageResponse)
async def delete_comment(
    comment_id: int,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_async_session),
):
    """Delete your comment (soft delete)."""
    result = await session.execute(
        select(Comment).where(Comment.id == comment_id)
    )
    comment = result.scalar_one_or_none()

    if not comment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Комментарий не найден",
        )

    # Owner or moderator can delete
    if comment.user_id != current_user.id and not current_user.is_moderator:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Нет прав на удаление",
        )

    # Soft delete
    comment.is_deleted = True
    comment.content = "[Комментарий удалён]"

    return MessageResponse(message="Комментарий удалён")


@router.post("/{comment_id}/like", response_model=MessageResponse)
async def like_comment(
    comment_id: int,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_async_session),
):
    """Like a comment."""
    result = await session.execute(
        select(Comment).where(Comment.id == comment_id)
    )
    comment = result.scalar_one_or_none()

    if not comment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Комментарий не найден",
        )

    # Simple increment (in real app, track user likes separately)
    comment.likes_count += 1

    return MessageResponse(message="Лайк добавлен")


# Moderation
@router.get("/moderation/pending", response_model=PaginatedResponse[CommentResponse])
async def list_pending_comments(
    pagination: PaginationDep = Depends(),
    current_user: User = Depends(get_moderator_user),
    session: AsyncSession = Depends(get_async_session),
):
    """List comments pending approval."""
    query = (
        select(Comment)
        .where(Comment.is_approved == False, Comment.is_deleted == False)
        .options(selectinload(Comment.user))
        .order_by(Comment.created_at.asc())
    )

    count_query = select(func.count(Comment.id)).where(
        Comment.is_approved == False, Comment.is_deleted == False
    )
    total = await session.scalar(count_query)

    query = query.offset(pagination.offset).limit(pagination.limit)
    result = await session.execute(query)
    comments = result.scalars().all()

    return PaginatedResponse.create(
        items=[CommentResponse.model_validate(c) for c in comments],
        total=total or 0,
        page=pagination.page,
        per_page=pagination.per_page,
    )


@router.post("/{comment_id}/approve", response_model=MessageResponse)
async def approve_comment(
    comment_id: int,
    current_user: User = Depends(get_moderator_user),
    session: AsyncSession = Depends(get_async_session),
):
    """Approve a comment."""
    result = await session.execute(
        select(Comment).where(Comment.id == comment_id)
    )
    comment = result.scalar_one_or_none()

    if not comment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Комментарий не найден",
        )

    comment.is_approved = True

    return MessageResponse(message="Комментарий одобрен")
