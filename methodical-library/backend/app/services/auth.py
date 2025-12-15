"""
Authentication service.
"""

from datetime import datetime, timedelta, timezone
from typing import Optional

import httpx
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.models.user import User, UserRole, AuthProvider
from app.schemas.auth import Token, RegisterRequest, GoogleAuthRequest
from app.schemas.user import UserCreate
from app.utils.security import (
    verify_password,
    get_password_hash,
    create_access_token,
    create_refresh_token,
    generate_verification_token,
    generate_reset_token,
    verify_token,
)


class AuthService:
    """Service for authentication operations."""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def authenticate(
        self, email: str, password: str
    ) -> Optional[User]:
        """
        Authenticate user by email and password.

        Args:
            email: User email
            password: Plain text password

        Returns:
            User if authenticated, None otherwise
        """
        result = await self.session.execute(
            select(User).where(User.email == email)
        )
        user = result.scalar_one_or_none()

        if not user:
            return None

        if not user.password_hash:
            return None  # User registered via OAuth

        if not verify_password(password, user.password_hash):
            return None

        if not user.is_active:
            return None

        if user.is_banned:
            return None

        return user

    async def register(self, data: RegisterRequest) -> User:
        """
        Register new user.

        Args:
            data: Registration data

        Returns:
            Created user

        Raises:
            ValueError: If email or username already exists
        """
        # Check email
        result = await self.session.execute(
            select(User).where(User.email == data.email)
        )
        if result.scalar_one_or_none():
            raise ValueError("Пользователь с таким email уже существует")

        # Check username
        result = await self.session.execute(
            select(User).where(User.username == data.username)
        )
        if result.scalar_one_or_none():
            raise ValueError("Пользователь с таким именем уже существует")

        # Create user
        user = User(
            email=data.email,
            username=data.username,
            password_hash=get_password_hash(data.password),
            full_name=data.full_name,
            preferred_language=data.preferred_language,
            role=UserRole.USER,
            auth_provider=AuthProvider.LOCAL,
            verification_token=generate_verification_token(),
        )

        self.session.add(user)
        await self.session.flush()
        await self.session.refresh(user)

        return user

    async def authenticate_google(self, credential: str) -> tuple[User, bool]:
        """
        Authenticate or register user via Google OAuth.

        Args:
            credential: Google ID token

        Returns:
            Tuple of (User, is_new_user)
        """
        # Verify Google token
        google_user = await self._verify_google_token(credential)

        if not google_user:
            raise ValueError("Недействительный токен Google")

        google_id = google_user["sub"]
        email = google_user["email"]

        # Check if user exists by Google ID
        result = await self.session.execute(
            select(User).where(User.google_id == google_id)
        )
        user = result.scalar_one_or_none()

        if user:
            # Update last login
            user.last_login_at = datetime.now(timezone.utc)
            return user, False

        # Check if user exists by email
        result = await self.session.execute(
            select(User).where(User.email == email)
        )
        user = result.scalar_one_or_none()

        if user:
            # Link Google account
            user.google_id = google_id
            user.auth_provider = AuthProvider.GOOGLE
            if not user.is_verified:
                user.is_verified = True
                user.email_verified_at = datetime.now(timezone.utc)
            user.last_login_at = datetime.now(timezone.utc)
            return user, False

        # Create new user
        username = await self._generate_unique_username(
            google_user.get("name", email.split("@")[0])
        )

        user = User(
            email=email,
            username=username,
            full_name=google_user.get("name"),
            google_id=google_id,
            avatar_url=google_user.get("picture"),
            auth_provider=AuthProvider.GOOGLE,
            role=UserRole.USER,
            is_verified=True,
            email_verified_at=datetime.now(timezone.utc),
        )

        self.session.add(user)
        await self.session.flush()
        await self.session.refresh(user)

        return user, True

    async def _verify_google_token(self, token: str) -> Optional[dict]:
        """Verify Google ID token and return user info."""
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    f"https://oauth2.googleapis.com/tokeninfo?id_token={token}"
                )

                if response.status_code != 200:
                    return None

                data = response.json()

                # Verify audience
                if data.get("aud") != settings.google_client_id:
                    return None

                return data
        except Exception:
            return None

    async def _generate_unique_username(self, base_name: str) -> str:
        """Generate unique username from base name."""
        import re

        # Clean base name
        username = re.sub(r'[^\w]', '', base_name.lower())[:50]

        if not username:
            username = "user"

        # Check if unique
        result = await self.session.execute(
            select(User).where(User.username == username)
        )
        if not result.scalar_one_or_none():
            return username

        # Add numbers until unique
        counter = 1
        while True:
            test_username = f"{username}{counter}"
            result = await self.session.execute(
                select(User).where(User.username == test_username)
            )
            if not result.scalar_one_or_none():
                return test_username
            counter += 1

    def create_tokens(self, user: User, remember_me: bool = False) -> Token:
        """
        Create access and refresh tokens for user.

        Args:
            user: User instance
            remember_me: Extended refresh token lifetime

        Returns:
            Token object with access and refresh tokens
        """
        access_token = create_access_token(
            subject=user.id,
            role=user.role.value,
        )

        refresh_expires = timedelta(days=settings.refresh_token_expire_days)
        if remember_me:
            refresh_expires = timedelta(days=30)

        refresh_token = create_refresh_token(
            subject=user.id,
            expires_delta=refresh_expires,
        )

        return Token(
            access_token=access_token,
            refresh_token=refresh_token,
            token_type="bearer",
            expires_in=settings.access_token_expire_minutes * 60,
        )

    async def refresh_access_token(self, refresh_token: str) -> Optional[Token]:
        """
        Refresh access token using refresh token.

        Args:
            refresh_token: Valid refresh token

        Returns:
            New Token object or None if invalid
        """
        payload = verify_token(refresh_token, "refresh")
        if not payload:
            return None

        user_id = int(payload["sub"])

        result = await self.session.execute(
            select(User).where(User.id == user_id)
        )
        user = result.scalar_one_or_none()

        if not user or not user.is_active or user.is_banned:
            return None

        return self.create_tokens(user)

    async def request_password_reset(self, email: str) -> Optional[str]:
        """
        Generate password reset token.

        Args:
            email: User email

        Returns:
            Reset token or None if user not found
        """
        result = await self.session.execute(
            select(User).where(User.email == email)
        )
        user = result.scalar_one_or_none()

        if not user:
            return None

        if user.auth_provider != AuthProvider.LOCAL:
            return None  # Can't reset password for OAuth users

        token = generate_reset_token()
        user.reset_token = token
        user.reset_token_expires = datetime.now(timezone.utc) + timedelta(hours=24)

        return token

    async def reset_password(self, token: str, new_password: str) -> bool:
        """
        Reset password using token.

        Args:
            token: Reset token
            new_password: New password

        Returns:
            True if successful
        """
        result = await self.session.execute(
            select(User).where(
                User.reset_token == token,
                User.reset_token_expires > datetime.now(timezone.utc),
            )
        )
        user = result.scalar_one_or_none()

        if not user:
            return False

        user.password_hash = get_password_hash(new_password)
        user.reset_token = None
        user.reset_token_expires = None

        return True

    async def verify_email(self, token: str) -> bool:
        """
        Verify user email.

        Args:
            token: Verification token

        Returns:
            True if successful
        """
        result = await self.session.execute(
            select(User).where(User.verification_token == token)
        )
        user = result.scalar_one_or_none()

        if not user:
            return False

        user.is_verified = True
        user.email_verified_at = datetime.now(timezone.utc)
        user.verification_token = None

        return True

    async def update_last_login(self, user: User) -> None:
        """Update user's last login timestamp."""
        user.last_login_at = datetime.now(timezone.utc)
