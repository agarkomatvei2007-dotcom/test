"""
Storage service for MinIO S3-compatible storage.
"""

import io
from datetime import timedelta
from typing import BinaryIO, Optional, Tuple

from minio import Minio
from minio.error import S3Error

from app.config import settings


class StorageService:
    """Service for file storage operations using MinIO."""

    def __init__(self):
        self.client = Minio(
            settings.minio_endpoint,
            access_key=settings.minio_access_key,
            secret_key=settings.minio_secret_key,
            secure=settings.minio_use_ssl,
        )
        self._ensure_buckets()

    def _ensure_buckets(self) -> None:
        """Ensure required buckets exist."""
        buckets = [
            settings.minio_bucket_materials,
            settings.minio_bucket_avatars,
            settings.minio_bucket_thumbnails,
        ]

        for bucket in buckets:
            try:
                if not self.client.bucket_exists(bucket):
                    self.client.make_bucket(bucket)
                    # Set public read policy for thumbnails and avatars
                    if bucket in (settings.minio_bucket_avatars, settings.minio_bucket_thumbnails):
                        self._set_public_read_policy(bucket)
            except S3Error as e:
                print(f"Error creating bucket {bucket}: {e}")

    def _set_public_read_policy(self, bucket: str) -> None:
        """Set public read policy for a bucket."""
        policy = {
            "Version": "2012-10-17",
            "Statement": [
                {
                    "Effect": "Allow",
                    "Principal": {"AWS": "*"},
                    "Action": ["s3:GetObject"],
                    "Resource": [f"arn:aws:s3:::{bucket}/*"],
                }
            ],
        }
        import json
        self.client.set_bucket_policy(bucket, json.dumps(policy))

    async def upload_file(
        self,
        file: BinaryIO,
        filename: str,
        content_type: str,
        bucket: str,
        folder: str = "",
    ) -> Tuple[str, str]:
        """
        Upload a file to storage.

        Args:
            file: File-like object
            filename: Target filename
            content_type: MIME type
            bucket: Target bucket
            folder: Optional folder path

        Returns:
            Tuple of (file_path, file_url)
        """
        # Build object path
        object_name = f"{folder}/{filename}" if folder else filename
        object_name = object_name.lstrip("/")

        # Get file size
        file.seek(0, 2)
        file_size = file.tell()
        file.seek(0)

        try:
            self.client.put_object(
                bucket_name=bucket,
                object_name=object_name,
                data=file,
                length=file_size,
                content_type=content_type,
            )
        except S3Error as e:
            raise Exception(f"Failed to upload file: {e}")

        # Build URL
        file_url = self._get_file_url(bucket, object_name)

        return object_name, file_url

    async def upload_bytes(
        self,
        data: bytes,
        filename: str,
        content_type: str,
        bucket: str,
        folder: str = "",
    ) -> Tuple[str, str]:
        """Upload bytes data to storage."""
        file_obj = io.BytesIO(data)
        return await self.upload_file(file_obj, filename, content_type, bucket, folder)

    async def delete_file(self, file_path: str, bucket: Optional[str] = None) -> bool:
        """
        Delete a file from storage.

        Args:
            file_path: Object path or full URL
            bucket: Bucket name (required if file_path is object path)

        Returns:
            True if deleted successfully
        """
        # Extract bucket and object from URL if needed
        if file_path.startswith("http"):
            bucket, object_name = self._parse_url(file_path)
        else:
            object_name = file_path
            bucket = bucket or settings.minio_bucket_materials

        try:
            self.client.remove_object(bucket, object_name)
            return True
        except S3Error:
            return False

    async def get_file(self, file_path: str, bucket: str) -> Optional[bytes]:
        """
        Get file contents.

        Args:
            file_path: Object path
            bucket: Bucket name

        Returns:
            File contents as bytes
        """
        try:
            response = self.client.get_object(bucket, file_path)
            return response.read()
        except S3Error:
            return None
        finally:
            if 'response' in locals():
                response.close()
                response.release_conn()

    async def get_presigned_url(
        self,
        file_path: str,
        bucket: str,
        expires: int = 3600,
    ) -> str:
        """
        Get presigned URL for downloading a file.

        Args:
            file_path: Object path
            bucket: Bucket name
            expires: URL expiration in seconds

        Returns:
            Presigned URL
        """
        try:
            url = self.client.presigned_get_object(
                bucket,
                file_path,
                expires=timedelta(seconds=expires),
            )
            return url
        except S3Error as e:
            raise Exception(f"Failed to generate presigned URL: {e}")

    async def get_presigned_upload_url(
        self,
        filename: str,
        content_type: str,
        bucket: str,
        folder: str = "",
        expires: int = 3600,
    ) -> str:
        """
        Get presigned URL for uploading a file.

        Args:
            filename: Target filename
            content_type: MIME type
            bucket: Target bucket
            folder: Optional folder path
            expires: URL expiration in seconds

        Returns:
            Presigned upload URL
        """
        object_name = f"{folder}/{filename}" if folder else filename
        object_name = object_name.lstrip("/")

        try:
            url = self.client.presigned_put_object(
                bucket,
                object_name,
                expires=timedelta(seconds=expires),
            )
            return url
        except S3Error as e:
            raise Exception(f"Failed to generate presigned upload URL: {e}")

    def _get_file_url(self, bucket: str, object_name: str) -> str:
        """Build public URL for a file."""
        protocol = "https" if settings.minio_use_ssl else "http"
        return f"{protocol}://{settings.minio_endpoint}/{bucket}/{object_name}"

    def _parse_url(self, url: str) -> Tuple[str, str]:
        """Parse bucket and object name from URL."""
        # Remove protocol
        path = url.split("://")[-1]
        # Remove endpoint
        path = path.replace(settings.minio_endpoint, "").lstrip("/")
        # Split bucket and object
        parts = path.split("/", 1)
        if len(parts) == 2:
            return parts[0], parts[1]
        return settings.minio_bucket_materials, parts[0]

    async def copy_file(
        self,
        source_bucket: str,
        source_path: str,
        dest_bucket: str,
        dest_path: str,
    ) -> Tuple[str, str]:
        """Copy a file within storage."""
        try:
            from minio.commonconfig import CopySource

            self.client.copy_object(
                dest_bucket,
                dest_path,
                CopySource(source_bucket, source_path),
            )
            file_url = self._get_file_url(dest_bucket, dest_path)
            return dest_path, file_url
        except S3Error as e:
            raise Exception(f"Failed to copy file: {e}")

    async def file_exists(self, file_path: str, bucket: str) -> bool:
        """Check if file exists."""
        try:
            self.client.stat_object(bucket, file_path)
            return True
        except S3Error:
            return False

    async def list_files(
        self,
        bucket: str,
        prefix: str = "",
        recursive: bool = True,
    ) -> list[str]:
        """List files in bucket with optional prefix."""
        try:
            objects = self.client.list_objects(
                bucket,
                prefix=prefix,
                recursive=recursive,
            )
            return [obj.object_name for obj in objects]
        except S3Error:
            return []
