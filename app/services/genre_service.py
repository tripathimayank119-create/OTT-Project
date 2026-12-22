"""Genre service."""

from typing import List

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ConflictError
from app.models.genre import Genre
from app.repositories.genre_repository import GenreRepository


class GenreService:
    def __init__(self, session: AsyncSession):
        self.genre_repo = GenreRepository(session)

    async def list(self) -> List[Genre]:
        return await self.genre_repo.list()

    async def create(self, name: str, slug: str) -> Genre:
        if await self.genre_repo.get_by_slug(slug) is not None:
            raise ConflictError("Genre slug already exists")
        if await self.genre_repo.get_by_name(name) is not None:
            raise ConflictError("Genre name already exists")
        genre = await self.genre_repo.create(name, slug)
        return genre
