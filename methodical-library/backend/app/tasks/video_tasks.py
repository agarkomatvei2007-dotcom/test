"""
Video processing Celery tasks.
"""

import os
import tempfile
from typing import List

from celery import shared_task

from app.config import settings


@shared_task(bind=True, max_retries=3)
def process_video(self, material_id: int, file_path: str):
    """
    Process uploaded video:
    - Generate thumbnail
    - Convert to multiple qualities
    - Generate HLS streams

    Args:
        material_id: Material ID
        file_path: Path to original video in storage
    """
    from app.services.storage import StorageService
    from app.services.video import VideoService

    storage = StorageService()
    video_service = VideoService()

    try:
        # Download video from storage
        with tempfile.TemporaryDirectory() as temp_dir:
            local_path = os.path.join(temp_dir, "original.mp4")

            # Download from MinIO
            video_data = storage.client.get_object(
                settings.minio_bucket_materials,
                file_path,
            )
            with open(local_path, "wb") as f:
                for chunk in video_data.stream(32 * 1024):
                    f.write(chunk)
            video_data.close()
            video_data.release_conn()

            # Get video info
            import asyncio
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)

            video_info = loop.run_until_complete(
                video_service.get_video_info(local_path)
            )

            # Generate thumbnail
            thumbnail_path = os.path.join(temp_dir, "thumbnail.jpg")
            loop.run_until_complete(
                video_service.generate_thumbnail(
                    local_path,
                    thumbnail_path,
                    time_offset=min(5, video_info["duration"] // 2),
                )
            )

            # Upload thumbnail
            with open(thumbnail_path, "rb") as f:
                thumb_storage_path, thumb_url = loop.run_until_complete(
                    storage.upload_file(
                        f,
                        f"thumbnail_{material_id}.jpg",
                        "image/jpeg",
                        settings.minio_bucket_thumbnails,
                        f"materials/{material_id}",
                    )
                )

            # Generate HLS streams
            hls_dir = os.path.join(temp_dir, "hls")
            qualities = ["360p", "720p"]

            # Add 1080p if source is high enough quality
            if video_info.get("height", 0) >= 1080:
                qualities.append("1080p")

            master_path, variant_paths = loop.run_until_complete(
                video_service.generate_hls(local_path, hls_dir, qualities)
            )

            # Upload HLS files
            hls_storage_folder = f"materials/{material_id}/hls"
            for root, dirs, files in os.walk(hls_dir):
                for file in files:
                    local_file_path = os.path.join(root, file)
                    rel_path = os.path.relpath(local_file_path, hls_dir)

                    content_type = "application/vnd.apple.mpegurl" if file.endswith(".m3u8") else "video/mp2t"

                    with open(local_file_path, "rb") as f:
                        loop.run_until_complete(
                            storage.upload_file(
                                f,
                                rel_path.replace("\\", "/"),
                                content_type,
                                settings.minio_bucket_materials,
                                hls_storage_folder,
                            )
                        )

            loop.close()

            # Update material in database
            _update_material_after_processing(
                material_id,
                video_info,
                thumb_url,
                f"{hls_storage_folder}/master.m3u8",
            )

            return {
                "status": "success",
                "material_id": material_id,
                "duration": video_info["duration"],
                "qualities": qualities,
            }

    except Exception as exc:
        # Update material with error
        _update_material_error(material_id, str(exc))

        # Retry with exponential backoff
        raise self.retry(exc=exc, countdown=60 * (2 ** self.request.retries))


@shared_task
def generate_thumbnails(material_id: int, file_path: str, timestamps: List[int]):
    """Generate multiple thumbnails at specified timestamps."""
    from app.services.storage import StorageService
    from app.services.video import VideoService

    storage = StorageService()
    video_service = VideoService()

    # Similar implementation to process_video but only thumbnails
    # ...
    pass


@shared_task
def cleanup_temp_files():
    """Clean up old temporary files from storage."""
    from app.services.storage import StorageService
    from datetime import datetime, timedelta

    storage = StorageService()

    # List temp files older than 24 hours
    temp_files = storage.client.list_objects(
        settings.minio_bucket_materials,
        prefix="temp/",
        recursive=True,
    )

    cutoff = datetime.utcnow() - timedelta(hours=24)
    deleted = 0

    for obj in temp_files:
        if obj.last_modified < cutoff:
            storage.client.remove_object(
                settings.minio_bucket_materials,
                obj.object_name,
            )
            deleted += 1

    return {"deleted_files": deleted}


def _update_material_after_processing(
    material_id: int,
    video_info: dict,
    thumbnail_url: str,
    hls_path: str,
):
    """Update material record after video processing."""
    from sqlalchemy import create_engine
    from sqlalchemy.orm import Session
    from app.config import settings
    from app.models.material import Material, MaterialFile, FileType

    # Create sync engine for Celery task
    sync_url = settings.database_url.replace("+asyncpg", "")
    engine = create_engine(sync_url)

    with Session(engine) as session:
        material = session.query(Material).filter(Material.id == material_id).first()
        if material:
            material.duration = video_info.get("duration")
            material.is_processing = False
            material.processing_error = None

            # Add thumbnail file record
            thumb_file = MaterialFile(
                material_id=material_id,
                file_type=FileType.THUMBNAIL,
                file_path=thumbnail_url,
                file_url=thumbnail_url,
                file_name="thumbnail.jpg",
                mime_type="image/jpeg",
            )
            session.add(thumb_file)

            # Add HLS master file record
            hls_file = MaterialFile(
                material_id=material_id,
                file_type=FileType.HLS_MASTER,
                file_path=hls_path,
                file_url=f"http://{settings.minio_endpoint}/{settings.minio_bucket_materials}/{hls_path}",
                file_name="master.m3u8",
                mime_type="application/vnd.apple.mpegurl",
            )
            session.add(hls_file)

            session.commit()


def _update_material_error(material_id: int, error_message: str):
    """Update material with processing error."""
    from sqlalchemy import create_engine
    from sqlalchemy.orm import Session
    from app.config import settings
    from app.models.material import Material

    sync_url = settings.database_url.replace("+asyncpg", "")
    engine = create_engine(sync_url)

    with Session(engine) as session:
        material = session.query(Material).filter(Material.id == material_id).first()
        if material:
            material.is_processing = False
            material.processing_error = error_message[:1000]  # Limit error length
            session.commit()
