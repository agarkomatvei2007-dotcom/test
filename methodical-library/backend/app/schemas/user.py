"""
User schemas for request/response validation.
"""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, EmailStr, Field, field_validator

from app.models.user import UserRole, AuthProvider


class UserBase(BaseModel):
    """Base user schema with common fields."""

    email: EmailStr
    username: str = Field(..., min_length=3, max_length=100, pattern="^[a-zA-Z0-9_-]+$")
    full_name: Optional[str] = Field(None, max_length=255)


class UserCreate(UserBase):
    """Schema for user registration."""

    password: str = Field(..., min_length=8, max_length=100)
    password_confirm: str = Field(..., min_length=8, max_length=100)

    @field_validator("password")
    @classmethod
    def validate_password(cls, v: str) -> str:
        """Validate password strength."""
        if not any(c.isupper() for c in v):
            raise ValueError("Пароль должен содержать хотя бы одну заглавную букву")
        if not any(c.islower() for c in v):
            raise ValueError("Пароль должен содержать хотя бы одну строчную букву")
        if not any(c.isdigit() for c in v):
            raise ValueError("Пароль должен содержать хотя бы одну цифру")
        return v

    @field_validator("password_confirm")
    @classmethod
    def passwords_match(cls, v: str, info) -> str:
        """Validate that passwords match."""
        if "password" in info.data and v != info.data["password"]:
            raise ValueError("Пароли не совпадают")
        return v


class UserUpdate(BaseModel):
    """Schema for updating user profile."""

    full_name: Optional[str] = Field(None, max_length=255)
    institution: Optional[str] = Field(None, max_length=255)
    region: Optional[str] = Field(None, max_length=100)
    city: Optional[str] = Field(None, max_length=100)
    bio: Optional[str] = Field(None, max_length=2000)
    phone: Optional[str] = Field(None, max_length=20)
    website: Optional[str] = Field(None, max_length=255)
    preferred_language: Optional[str] = Field(None, pattern="^(ru|kk)$")
    email_notifications: Optional[bool] = None


class UserResponse(BaseModel):
    """Schema for user response."""

    id: int
    email: EmailStr
    username: str
    full_name: Optional[str]
    role: UserRole
    institution: Optional[str]
    region: Optional[str]
    city: Optional[str]
    avatar_url: Optional[str]
    is_verified: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class UserProfile(UserResponse):
    """Extended user profile with additional fields."""

    bio: Optional[str]
    phone: Optional[str]
    website: Optional[str]
    preferred_language: str
    email_notifications: bool
    auth_provider: AuthProvider
    materials_count: Optional[int] = 0
    collections_count: Optional[int] = 0
    followers_count: Optional[int] = 0
    following_count: Optional[int] = 0
    last_login_at: Optional[datetime]
    updated_at: datetime

    model_config = {"from_attributes": True}


class UserInDB(UserResponse):
    """User schema with database fields (internal use)."""

    password_hash: Optional[str]
    is_active: bool
    is_banned: bool
    google_id: Optional[str]
    verification_token: Optional[str]
    reset_token: Optional[str]
    reset_token_expires: Optional[datetime]
    email_verified_at: Optional[datetime]

    model_config = {"from_attributes": True}


class UserListItem(BaseModel):
    """Minimal user info for lists."""

    id: int
    username: str
    full_name: Optional[str]
    avatar_url: Optional[str]
    role: UserRole

    model_config = {"from_attributes": True}


class ChangePasswordRequest(BaseModel):
    """Schema for password change."""

    current_password: str = Field(..., min_length=8)
    new_password: str = Field(..., min_length=8)
    new_password_confirm: str = Field(..., min_length=8)

    @field_validator("new_password")
    @classmethod
    def validate_password(cls, v: str) -> str:
        """Validate password strength."""
        if not any(c.isupper() for c in v):
            raise ValueError("Пароль должен содержать хотя бы одну заглавную букву")
        if not any(c.islower() for c in v):
            raise ValueError("Пароль должен содержать хотя бы одну строчную букву")
        if not any(c.isdigit() for c in v):
            raise ValueError("Пароль должен содержать хотя бы одну цифру")
        return v

    @field_validator("new_password_confirm")
    @classmethod
    def passwords_match(cls, v: str, info) -> str:
        """Validate that passwords match."""
        if "new_password" in info.data and v != info.data["new_password"]:
            raise ValueError("Пароли не совпадают")
        return v
