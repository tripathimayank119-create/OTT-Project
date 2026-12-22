"""Authentication endpoints."""

from typing import Dict

from fastapi import APIRouter, Depends, status
from fastapi.security import OAuth2PasswordBearer

from app.core.dependencies import get_db
from app.core.rate_limiter import login_rate_limit, register_rate_limit
from app.schemas.auth import (
    PasswordResetConfirm,
    PasswordResetRequest,
    RefreshTokenRequest,
    TokenPair,
    UserCreate,
    UserLogin,
)
from app.schemas.user import UserRead
from app.services.auth_service import AuthService

router = APIRouter(prefix="/auth", tags=["Authentication"])


def get_auth_service(session=Depends(get_db)) -> AuthService:
    return AuthService(session)


@router.post("/register", status_code=status.HTTP_201_CREATED, response_model=TokenPair, dependencies=[Depends(register_rate_limit)])
async def register(user_data: UserCreate, auth_service: AuthService = Depends(get_auth_service)) -> TokenPair:
    """Register a new user and return access and refresh tokens."""
    return await auth_service.register(user_data)


@router.post("/login", response_model=TokenPair, dependencies=[Depends(login_rate_limit)])
async def login(user_data: UserLogin, auth_service: AuthService = Depends(get_auth_service)) -> TokenPair:
    """Login and return access and refresh tokens."""
    return await auth_service.login(user_data)


@router.post("/refresh", response_model=TokenPair)
async def refresh(payload: RefreshTokenRequest, auth_service: AuthService = Depends(get_auth_service)) -> TokenPair:
    """Exchange a refresh token for a new token pair."""
    return await auth_service.refresh(payload.refresh_token)


@router.post("/logout")
async def logout(payload: RefreshTokenRequest, auth_service: AuthService = Depends(get_auth_service)) -> Dict[str, str]:
    """Revoke a refresh token."""
    await auth_service.logout(payload.refresh_token)
    return {"message": "Logged out"}


@router.post("/reset-password")
async def reset_password_request(payload: PasswordResetRequest, auth_service: AuthService = Depends(get_auth_service)) -> Dict[str, object]:
    """Request a password reset token."""
    result = await auth_service.forgot_password(payload.email)
    return {"reset_token": result.get("reset_token")}


@router.post("/reset-password/confirm")
async def reset_password_confirm(payload: PasswordResetConfirm, auth_service: AuthService = Depends(get_auth_service)) -> Dict[str, str]:
    """Confirm a password reset with a token."""
    await auth_service.reset_password(payload.token, payload.new_password)
    return {"message": "Password reset successfully"}
