"""User service."""

from typing import List

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.repositories.user_repository import UserRepository
from app.schemas.user import UserRead, UserUpdate


class UserService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.user_repo = UserRepository(session)

    async def get_me(self, user_id: int) -> User:
        user = await self.user_repo.get_by_id(user_id)
        if user is None:
            from app.core.exceptions import NotFoundError

            raise NotFoundError("User not found")
        return user

    async def update_me(self, user_id: int, data: UserUpdate) -> User:
        user = await self.get_me(user_id)
        fields = {k: v for k, v in data.model_dump(exclude_unset=True).items() if v is not None}
        if "email" in fields and fields["email"] is not None:
            existing = await self.user_repo.get_by_email(fields["email"])
            if existing is not None and existing.id != user.id:
                from app.core.exceptions import ConflictError

                raise ConflictError("Email already registered")
        await self.user_repo.update(user, **fields)
        return user

    async def list(self) -> List[User]:
        return await self.user_repo.list()
