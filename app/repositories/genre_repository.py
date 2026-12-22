"""Genre repository."""

from typing import List, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.genre import Genre


class GenreRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_by_id(self, genre_id: int) -> Optional[Genre]:
        result = await self.session.execute(select(Genre).where(Genre.id == genre_id))
        return result.scalar_one_or_none()

    async def get_by_name(self, name: str) -> Optional[Genre]:
        result = await self.session.execute(select(Genre).where(Genre.name == name))
        return result.scalar_one_or_none()

    async def get_by_slug(self, slug: str) -> Optional[Genre]:
        result = await self.session.execute(select(Genre).where(Genre.slug == slug))
        return result.scalar_one_or_none()

    async def list(self) -> List[Genre]:
        result = await self.session.execute(select(Genre))
        return result.scalars().all()

    async def create(self, name: str, slug: str) -> Genre:
        genre = Genre(name=name, slug=slug)
        self.session.add(genre)
        await self.session.flush()
        await self.session.commit()
        return genre

    async def delete(self, genre: Genre) -> None:
        await self.session.delete(genre)
        await self.session.flush()
        await self.session.commit()
