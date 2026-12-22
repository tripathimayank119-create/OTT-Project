"""Authentication service: register, login, token refresh, logout, password reset."""

from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.security import (
    REFRESH_TOKEN_TYPE,
    USER_ROLE,
    create_access_token,
    create_refresh_token,
    decode_refresh_token,
    hash_password,
    verify_password,
)
from app.models.refresh_token import RefreshToken
from app.models.user import User
from app.repositories.refresh_token_repository import RefreshTokenRepository, hash_token
from app.repositories.user_repository import UserRepository
from app.schemas.auth import UserCreate, UserLogin
from app.core.exceptions import ConflictError


class AuthService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.user_repo = UserRepository(session)
        self.refresh_token_repo = RefreshTokenRepository(session)

    @staticmethod
    def _refresh_expiry() -> datetime:
        return datetime.now(timezone.utc) + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)

    @staticmethod
    def _is_token_expired(token_record: RefreshToken, now: datetime) -> bool:
        expires_at = token_record.expires_at
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=timezone.utc)
        return expires_at < now

    async def register(self, user_data: UserCreate) -> dict:
        """Register a new user and return a token pair."""
        if await self.user_repo.get_by_email(user_data.email) is not None:
            raise ConflictError("Email already registered")
        if await self.user_repo.get_by_username(user_data.username) is not None:
            raise ConflictError("Username already taken")

        user = User(
            username=user_data.username,
            email=user_data.email,
            hashed_password=hash_password(user_data.password),
            role=USER_ROLE,
        )
        await self.user_repo.add(user)
        access_token = create_access_token(subject=user.id)
        refresh_token = create_refresh_token(subject=user.id)
        await self.refresh_token_repo.add(
            RefreshToken(
                user_id=user.id,
                token_hash=hash_token(refresh_token),
                purpose=REFRESH_TOKEN_TYPE,
                expires_at=self._refresh_expiry(),
            )
        )
        return {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "bearer",
        }

    async def login(self, user_data: UserLogin) -> dict:
        """Login and return a token pair."""
        user = await self.user_repo.get_by_email(user_data.email)
        if user is None or not verify_password(user_data.password, user.hashed_password):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Incorrect email or password",
            )
        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Account is inactive",
            )
        access_token = create_access_token(subject=user.id)
        refresh_token = create_refresh_token(subject=user.id)
        await self.refresh_token_repo.add(
            RefreshToken(
                user_id=user.id,
                token_hash=hash_token(refresh_token),
                purpose=REFRESH_TOKEN_TYPE,
                expires_at=self._refresh_expiry(),
            )
        )
        return {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "bearer",
        }

    async def refresh(self, refresh_token: str) -> dict:
        """Rotate a refresh token and issue a new token pair."""
        try:
            payload = decode_refresh_token(refresh_token)
        except Exception:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid refresh token")
        token_record = await self.refresh_token_repo.get_by_token_hash(hash_token(refresh_token))
        now = datetime.now(timezone.utc)
        if token_record is None or token_record.revoked or self._is_token_expired(token_record, now):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid refresh token")
        user = await self.user_repo.get_by_id(int(payload["sub"]))
        if user is None:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")
        await self.refresh_token_repo.revoke(hash_token(refresh_token))
        access_token = create_access_token(subject=user.id)
        new_refresh_token = create_refresh_token(subject=user.id)
        await self.refresh_token_repo.add(
            RefreshToken(
                user_id=user.id,
                token_hash=hash_token(new_refresh_token),
                purpose=REFRESH_TOKEN_TYPE,
                expires_at=self._refresh_expiry(),
            )
        )
        return {
            "access_token": access_token,
            "refresh_token": new_refresh_token,
            "token_type": "bearer",
        }

    async def logout(self, refresh_token: str) -> None:
        """Revoke a refresh token."""
        await self.refresh_token_repo.revoke(hash_token(refresh_token))

    async def forgot_password(self, email: str) -> dict:
        """Create a password reset token."""
        user = await self.user_repo.get_by_email(email)
        if user is None:
            return {"reset_token": None}
        reset_token = create_refresh_token(subject=user.id, extra={"purpose": "reset"})
        await self.refresh_token_repo.add(
            RefreshToken(
                user_id=user.id,
                token_hash=hash_token(reset_token),
                purpose="reset",
                expires_at=self._refresh_expiry(),
            )
        )
        return {"reset_token": reset_token}

    async def reset_password(self, token: str, new_password: str) -> None:
        """Reset a password using a reset token."""
        try:
            payload = decode_refresh_token(token)
        except Exception:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid reset token")
        token_record = await self.refresh_token_repo.get_by_token_hash(hash_token(token))
        now = datetime.now(timezone.utc)
        if token_record is None or token_record.revoked or self._is_token_expired(token_record, now):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid reset token")
        user = await self.user_repo.get_by_id(int(payload["sub"]))
        if user is None:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")
        user.hashed_password = hash_password(new_password)
        await self.user_repo.update(user)
