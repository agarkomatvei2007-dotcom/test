"""
Authentication API endpoints.
"""

from fastapi import APIRouter, Depends, HTTPException, status, Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_async_session
from app.models.user import User
from app.schemas.auth import (
    Token,
    LoginRequest,
    RegisterRequest,
    GoogleAuthRequest,
    RefreshTokenRequest,
    PasswordResetRequest,
    PasswordResetConfirm,
    EmailVerificationRequest,
    AuthResponse,
)
from app.schemas.user import UserResponse
from app.schemas.common import MessageResponse
from app.services.auth import AuthService
from app.api.deps import get_current_user


router = APIRouter()


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register(
    data: RegisterRequest,
    session: AsyncSession = Depends(get_async_session),
):
    """
    Register a new user.

    - **email**: Valid email address
    - **username**: Unique username (3-100 chars, alphanumeric, underscore, hyphen)
    - **password**: Min 8 chars with uppercase, lowercase, and number
    - **password_confirm**: Must match password
    - **full_name**: Optional full name
    - **preferred_language**: "ru" or "kk"
    - **agree_to_terms**: Must be True
    """
    if not data.agree_to_terms:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Необходимо принять условия использования",
        )

    if data.password != data.password_confirm:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Пароли не совпадают",
        )

    auth_service = AuthService(session)

    try:
        user = await auth_service.register(data)
        # TODO: Send verification email
        return user
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )


@router.post("/login", response_model=AuthResponse)
async def login(
    data: LoginRequest,
    session: AsyncSession = Depends(get_async_session),
):
    """
    Authenticate user and return tokens.

    - **email**: User email
    - **password**: User password
    - **remember_me**: Extended refresh token (30 days)
    """
    auth_service = AuthService(session)

    user = await auth_service.authenticate(data.email, data.password)

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Неверный email или пароль",
        )

    await auth_service.update_last_login(user)
    tokens = auth_service.create_tokens(user, data.remember_me)

    return AuthResponse(
        user=UserResponse.model_validate(user).model_dump(),
        tokens=tokens,
        message="Успешный вход в систему",
    )


@router.post("/google", response_model=AuthResponse)
async def google_auth(
    data: GoogleAuthRequest,
    session: AsyncSession = Depends(get_async_session),
):
    """
    Authenticate or register via Google OAuth.

    - **credential**: Google ID token from frontend
    """
    auth_service = AuthService(session)

    try:
        user, is_new = await auth_service.authenticate_google(data.credential)
        tokens = auth_service.create_tokens(user)

        message = "Аккаунт создан" if is_new else "Успешный вход через Google"

        return AuthResponse(
            user=UserResponse.model_validate(user).model_dump(),
            tokens=tokens,
            message=message,
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )


@router.post("/refresh", response_model=Token)
async def refresh_token(
    data: RefreshTokenRequest,
    session: AsyncSession = Depends(get_async_session),
):
    """
    Refresh access token using refresh token.

    - **refresh_token**: Valid refresh token
    """
    auth_service = AuthService(session)

    tokens = await auth_service.refresh_access_token(data.refresh_token)

    if not tokens:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Недействительный refresh token",
        )

    return tokens


@router.post("/logout", response_model=MessageResponse)
async def logout(
    current_user: User = Depends(get_current_user),
):
    """
    Logout current user.

    In a production system, this would:
    - Invalidate the refresh token
    - Add access token to blacklist
    """
    # TODO: Implement token blacklisting with Redis
    return MessageResponse(message="Успешный выход из системы")


@router.post("/password-reset/request", response_model=MessageResponse)
async def request_password_reset(
    data: PasswordResetRequest,
    session: AsyncSession = Depends(get_async_session),
):
    """
    Request password reset email.

    - **email**: User email address
    """
    auth_service = AuthService(session)

    token = await auth_service.request_password_reset(data.email)

    # Always return success to prevent email enumeration
    # TODO: Send reset email if token exists

    return MessageResponse(
        message="Если аккаунт существует, письмо для сброса пароля отправлено"
    )


@router.post("/password-reset/confirm", response_model=MessageResponse)
async def confirm_password_reset(
    data: PasswordResetConfirm,
    session: AsyncSession = Depends(get_async_session),
):
    """
    Reset password using token.

    - **token**: Reset token from email
    - **new_password**: New password
    - **new_password_confirm**: Confirm new password
    """
    if data.new_password != data.new_password_confirm:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Пароли не совпадают",
        )

    auth_service = AuthService(session)

    success = await auth_service.reset_password(data.token, data.new_password)

    if not success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Недействительный или истёкший токен",
        )

    return MessageResponse(message="Пароль успешно изменён")


@router.post("/verify-email", response_model=MessageResponse)
async def verify_email(
    data: EmailVerificationRequest,
    session: AsyncSession = Depends(get_async_session),
):
    """
    Verify user email address.

    - **token**: Verification token from email
    """
    auth_service = AuthService(session)

    success = await auth_service.verify_email(data.token)

    if not success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Недействительный токен верификации",
        )

    return MessageResponse(message="Email успешно подтверждён")


@router.get("/me", response_model=UserResponse)
async def get_current_user_info(
    current_user: User = Depends(get_current_user),
):
    """Get current authenticated user information."""
    return current_user


@router.post("/resend-verification", response_model=MessageResponse)
async def resend_verification_email(
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_async_session),
):
    """Resend email verification link."""
    if current_user.is_verified:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email уже подтверждён",
        )

    # Generate new token
    from app.utils.security import generate_verification_token
    current_user.verification_token = generate_verification_token()

    # TODO: Send verification email

    return MessageResponse(message="Письмо для подтверждения отправлено")
