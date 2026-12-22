"""Refresh token repository."""

import hashlib
from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.refresh_token import RefreshToken


def hash_token(token: str) -> str:
    """Hash a token before storing it."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


class RefreshTokenRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_by_token_hash(self, token_hash: str) -> Optional[RefreshToken]:
        result = await self.session.execute(
            select(RefreshToken).where(RefreshToken.token_hash == token_hash)
        )
        return result.scalar_one_or_none()

    async def add(self, token: RefreshToken) -> RefreshToken:
        self.session.add(token)
        await self.session.flush()
        await self.session.commit()
        return token

    async def revoke(self, token_hash: str) -> bool:
        result = await self.session.execute(
            select(RefreshToken).where(
                RefreshToken.token_hash == token_hash,
                RefreshToken.revoked.is_(False),
            )
        )
        token = result.scalar_one_or_none()
        if token is not None:
            token.revoked = True
            await self.session.flush()
            await self.session.commit()
            return True
        return False

    async def revoke_all_for_user(self, user_id: int) -> int:
        from sqlalchemy import update

        result = await self.session.execute(
            update(RefreshToken).where(
                RefreshToken.user_id == user_id,
                RefreshToken.revoked.is_(False),
            )
        )
        await self.session.flush()
        await self.session.commit()
        return result.rowcount if result.rowcount is not None else 0
