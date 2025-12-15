"""
Application configuration using Pydantic Settings.
Loads environment variables with validation.
"""

from functools import lru_cache
from typing import List, Optional

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Application
    app_name: str = "Методическая копилка"
    app_env: str = Field(default="development", alias="APP_ENV")
    debug: bool = Field(default=True, alias="DEBUG")

    # Security
    secret_key: str = Field(..., min_length=32)
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 7

    # Database
    database_url: str = Field(
        ...,
        description="PostgreSQL connection string",
    )

    @property
    def database_url_sync(self) -> str:
        """Synchronous database URL for Alembic migrations."""
        return self.database_url.replace("+asyncpg", "")

    # Redis
    redis_url: str = Field(default="redis://localhost:6379/0")

    # MinIO / S3
    minio_endpoint: str = Field(default="localhost:9000")
    minio_access_key: str = Field(default="minioadmin")
    minio_secret_key: str = Field(default="minioadmin123")
    minio_use_ssl: bool = Field(default=False)
    minio_bucket_materials: str = Field(default="materials")
    minio_bucket_avatars: str = Field(default="avatars")
    minio_bucket_thumbnails: str = Field(default="thumbnails")

    # Meilisearch
    meilisearch_url: str = Field(default="http://localhost:7700")
    meilisearch_key: str = Field(default="masterKey123")

    # Google OAuth
    google_client_id: Optional[str] = Field(default=None)
    google_client_secret: Optional[str] = Field(default=None)

    # Frontend
    frontend_url: str = Field(default="http://localhost:3000")

    # CORS
    cors_origins: List[str] = Field(
        default=["http://localhost:3000", "http://localhost:8000"]
    )

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, v):
        if isinstance(v, str):
            return [origin.strip() for origin in v.split(",")]
        return v

    # Email
    smtp_host: Optional[str] = Field(default=None)
    smtp_port: int = Field(default=587)
    smtp_user: Optional[str] = Field(default=None)
    smtp_password: Optional[str] = Field(default=None)
    smtp_from: str = Field(default="noreply@methodical-library.kz")

    # FFmpeg / Video processing
    ffmpeg_path: str = Field(default="/usr/bin/ffmpeg")
    video_quality_presets: List[str] = Field(
        default=["360p", "480p", "720p", "1080p"]
    )
    max_video_size_mb: int = Field(default=2048)
    max_document_size_mb: int = Field(default=100)

    @field_validator("video_quality_presets", mode="before")
    @classmethod
    def parse_quality_presets(cls, v):
        if isinstance(v, str):
            return [preset.strip() for preset in v.split(",")]
        return v

    # Rate limiting
    rate_limit_per_minute: int = Field(default=60)
    rate_limit_per_hour: int = Field(default=1000)

    # Localization
    default_language: str = Field(default="ru")
    supported_languages: List[str] = Field(default=["ru", "kk"])
    timezone: str = Field(default="Asia/Almaty")

    @field_validator("supported_languages", mode="before")
    @classmethod
    def parse_languages(cls, v):
        if isinstance(v, str):
            return [lang.strip() for lang in v.split(",")]
        return v


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()


# Global settings instance
settings = get_settings()
