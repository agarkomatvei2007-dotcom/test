"""
File upload API endpoints.
"""

import os
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_async_session
from app.models.user import User
from app.models.material import Material, MaterialFile, FileType
from app.schemas.material import MaterialFileResponse
from app.schemas.common import MessageResponse
from app.api.deps import get_current_user
from app.config import settings

router = APIRouter()

# Allowed file types
ALLOWED_VIDEO_TYPES = {
    "video/mp4", "video/webm", "video/quicktime", "video/x-msvideo",
    "video/x-matroska", "video/mpeg"
}
ALLOWED_DOCUMENT_TYPES = {
    "application/pdf",
    "application/msword",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "application/vnd.ms-excel",
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "application/vnd.ms-powerpoint",
    "application/vnd.openxmlformats-officedocument.presentationml.presentation",
    "text/plain",
}
ALLOWED_IMAGE_TYPES = {
    "image/jpeg", "image/png", "image/gif", "image/webp", "image/svg+xml"
}
ALLOWED_AUDIO_TYPES = {
    "audio/mpeg", "audio/wav", "audio/ogg", "audio/webm", "audio/mp4"
}


def get_allowed_types(material_type: str) -> set:
    """Get allowed MIME types for material type."""
    type_map = {
        "video": ALLOWED_VIDEO_TYPES,
        "document": ALLOWED_DOCUMENT_TYPES,
        "presentation": ALLOWED_DOCUMENT_TYPES,
        "image": ALLOWED_IMAGE_TYPES,
        "audio": ALLOWED_AUDIO_TYPES,
    }
    return type_map.get(material_type, set())


@router.post("/material/{material_id}/file", response_model=MaterialFileResponse)
async def upload_material_file(
    material_id: int,
    file: UploadFile = File(...),
    file_type: FileType = Form(default=FileType.ORIGINAL),
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_async_session),
):
    """
    Upload a file for a material.

    - Validates file type based on material type
    - Stores in MinIO
    - Creates MaterialFile record
    - Triggers video processing if needed
    """
    # Get material
    result = await session.execute(
        select(Material).where(Material.id == material_id)
    )
    material = result.scalar_one_or_none()

    if not material:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Материал не найден",
        )

    # Check ownership
    if material.author_id != current_user.id and not current_user.is_moderator:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Нет прав на загрузку",
        )

    # Validate file type
    content_type = file.content_type or "application/octet-stream"
    allowed_types = get_allowed_types(material.material_type.value)

    if file_type == FileType.ORIGINAL and content_type not in allowed_types:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Недопустимый тип файла: {content_type}",
        )

    # Check file size
    file.file.seek(0, 2)  # Seek to end
    file_size = file.file.tell()
    file.file.seek(0)  # Reset

    max_size = settings.max_video_size_mb * 1024 * 1024
    if material.material_type.value in ("document", "presentation"):
        max_size = settings.max_document_size_mb * 1024 * 1024

    if file_size > max_size:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Файл слишком большой. Максимум: {max_size // (1024*1024)} MB",
        )

    # Generate unique filename
    from app.utils.helpers import generate_unique_filename
    unique_filename = generate_unique_filename(file.filename or "file")

    # Upload to MinIO
    from app.services.storage import StorageService
    storage = StorageService()

    try:
        file_path, file_url = await storage.upload_file(
            file=file.file,
            filename=unique_filename,
            content_type=content_type,
            bucket=settings.minio_bucket_materials,
            folder=f"materials/{material_id}",
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Ошибка загрузки файла: {str(e)}",
        )

    # Create MaterialFile record
    material_file = MaterialFile(
        material_id=material_id,
        file_type=file_type,
        file_path=file_path,
        file_url=file_url,
        file_name=file.filename or unique_filename,
        mime_type=content_type,
        file_size=file_size,
    )
    session.add(material_file)

    # Update material
    material.file_size = file_size

    # Trigger video processing if video
    if material.material_type.value == "video" and file_type == FileType.ORIGINAL:
        material.is_processing = True
        # TODO: Trigger Celery task for video processing
        # from app.tasks.video_tasks import process_video
        # process_video.delay(material_id, file_path)

    await session.flush()
    await session.refresh(material_file)

    return MaterialFileResponse.model_validate(material_file)


@router.post("/avatar", response_model=dict)
async def upload_avatar(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_async_session),
):
    """Upload user avatar."""
    # Validate image type
    if file.content_type not in ALLOWED_IMAGE_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Недопустимый тип файла. Разрешены: JPEG, PNG, GIF, WebP",
        )

    # Check size (max 5MB for avatar)
    file.file.seek(0, 2)
    file_size = file.file.tell()
    file.file.seek(0)

    if file_size > 5 * 1024 * 1024:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Файл слишком большой. Максимум: 5 MB",
        )

    # Generate filename
    from app.utils.helpers import generate_unique_filename
    unique_filename = generate_unique_filename(file.filename or "avatar.jpg")

    # Upload to MinIO
    from app.services.storage import StorageService
    storage = StorageService()

    try:
        file_path, file_url = await storage.upload_file(
            file=file.file,
            filename=unique_filename,
            content_type=file.content_type,
            bucket=settings.minio_bucket_avatars,
            folder=f"users/{current_user.id}",
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Ошибка загрузки: {str(e)}",
        )

    # Delete old avatar if exists
    if current_user.avatar_url:
        try:
            await storage.delete_file(current_user.avatar_url)
        except Exception:
            pass  # Ignore deletion errors

    # Update user
    current_user.avatar_url = file_url

    return {"avatar_url": file_url, "message": "Аватар обновлён"}


@router.delete("/material/{material_id}/file/{file_id}", response_model=MessageResponse)
async def delete_material_file(
    material_id: int,
    file_id: int,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_async_session),
):
    """Delete a file from material."""
    # Get material
    result = await session.execute(
        select(Material).where(Material.id == material_id)
    )
    material = result.scalar_one_or_none()

    if not material:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Материал не найден",
        )

    if material.author_id != current_user.id and not current_user.is_moderator:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Нет прав на удаление",
        )

    # Get file
    file_result = await session.execute(
        select(MaterialFile).where(
            MaterialFile.id == file_id,
            MaterialFile.material_id == material_id,
        )
    )
    material_file = file_result.scalar_one_or_none()

    if not material_file:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Файл не найден",
        )

    # Delete from storage
    from app.services.storage import StorageService
    storage = StorageService()

    try:
        await storage.delete_file(material_file.file_path)
    except Exception:
        pass  # Continue even if storage deletion fails

    await session.delete(material_file)

    return MessageResponse(message="Файл удалён")


@router.get("/presigned-url")
async def get_presigned_upload_url(
    filename: str,
    content_type: str,
    material_id: Optional[int] = None,
    current_user: User = Depends(get_current_user),
):
    """
    Get presigned URL for direct upload to MinIO.

    Useful for large files to upload directly from browser.
    """
    from app.services.storage import StorageService
    storage = StorageService()

    from app.utils.helpers import generate_unique_filename
    unique_filename = generate_unique_filename(filename)

    folder = f"materials/{material_id}" if material_id else f"temp/{current_user.id}"

    try:
        presigned_url = await storage.get_presigned_upload_url(
            filename=unique_filename,
            content_type=content_type,
            bucket=settings.minio_bucket_materials,
            folder=folder,
            expires=3600,  # 1 hour
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Ошибка генерации URL: {str(e)}",
        )

    return {
        "upload_url": presigned_url,
        "file_path": f"{folder}/{unique_filename}",
        "expires_in": 3600,
    }
