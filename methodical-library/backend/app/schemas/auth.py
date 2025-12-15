"""
Authentication schemas.
"""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, EmailStr, Field


class Token(BaseModel):
    """JWT token response."""

    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int  # seconds


class TokenPayload(BaseModel):
    """JWT token payload."""

    sub: int  # user id
    exp: datetime
    iat: datetime
    type: str  # "access" or "refresh"
    role: Optional[str] = None


class LoginRequest(BaseModel):
    """Login request schema."""

    email: EmailStr
    password: str = Field(..., min_length=1)
    remember_me: bool = False


class RegisterRequest(BaseModel):
    """Registration request schema."""

    email: EmailStr
    username: str = Field(..., min_length=3, max_length=100, pattern="^[a-zA-Z0-9_-]+$")
    password: str = Field(..., min_length=8, max_length=100)
    password_confirm: str = Field(..., min_length=8, max_length=100)
    full_name: Optional[str] = Field(None, max_length=255)
    preferred_language: str = Field(default="ru", pattern="^(ru|kk)$")
    agree_to_terms: bool = Field(..., description="User must agree to terms")


class GoogleAuthRequest(BaseModel):
    """Google OAuth authentication request."""

    credential: str = Field(..., description="Google ID token")


class GoogleAuthCallback(BaseModel):
    """Google OAuth callback data."""

    code: str
    state: Optional[str] = None


class RefreshTokenRequest(BaseModel):
    """Refresh token request."""

    refresh_token: str


class PasswordResetRequest(BaseModel):
    """Password reset request (forgot password)."""

    email: EmailStr


class PasswordResetConfirm(BaseModel):
    """Password reset confirmation."""

    token: str
    new_password: str = Field(..., min_length=8, max_length=100)
    new_password_confirm: str = Field(..., min_length=8, max_length=100)


class EmailVerificationRequest(BaseModel):
    """Email verification request."""

    token: str


class AuthResponse(BaseModel):
    """Authentication response with user data."""

    user: dict
    tokens: Token
    message: str = "Успешная аутентификация"


class LogoutRequest(BaseModel):
    """Logout request."""

    refresh_token: Optional[str] = None
    all_devices: bool = False
