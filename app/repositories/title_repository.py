"""Title repository."""

from typing import List, Optional, Tuple

from sqlalchemy import func, select
from sqlalchemy import delete as delete_stmt
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.genre import Genre
from app.models.platform import Platform
from app.models.title import Title, TitleGenre, TitlePlatform


class TitleRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    def _order(self, sort: Optional[str]):
        if sort == "rating":
            return Title.rating.desc().nullslast()
        if sort == "year":
            return Title.release_year.desc().nullslast()
        if sort == "title":
            return Title.title.asc()
        return Title.id.asc()

    @staticmethod
    def _like(value: str) -> str:
        escaped = value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        return f"%{escaped}%"

    async def get_by_id(self, title_id: int) -> Optional[Title]:
        result = await self.session.execute(
            select(Title)
            .where(Title.id == title_id)
            .options(
                selectinload(Title.genres),
                selectinload(Title.platforms),
            )
        )
        return result.scalar_one_or_none()

    async def get_by_external_id(self, external_id: str) -> Optional[Title]:
        result = await self.session.execute(
            select(Title).where(Title.external_id == external_id)
        )
        return result.scalar_one_or_none()

    async def list(self, skip: int = 0, limit: int = 100) -> Tuple[List[Title], int]:
        total = (
            await self.session.execute(select(func.count()).select_from(Title))
        ).scalar_one()
        result = await self.session.execute(
            select(Title)
            .options(selectinload(Title.genres), selectinload(Title.platforms))
            .order_by(self._order(None))
            .offset(skip)
            .limit(limit)
        )
        return result.scalars().all(), total

    async def search(
        self,
        query: Optional[str] = None,
        content_type: Optional[str] = None,
        genre_id: Optional[int] = None,
        platform_id: Optional[int] = None,
        year: Optional[int] = None,
        rating_min: Optional[float] = None,
        rating_max: Optional[float] = None,
        language: Optional[str] = None,
        sort: Optional[str] = None,
    ) -> Tuple[List[Title], int]:
        stmt = select(Title)

        if query:
            pattern = self._like(query)
            stmt = stmt.where(
                (Title.title.ilike(pattern, escape="\\"))
                | (Title.description.ilike(pattern, escape="\\"))
            )
        if content_type is not None:
            stmt = stmt.where(Title.content_type == content_type)
        if genre_id is not None:
            stmt = stmt.where(Title.genres.any(Genre.id == genre_id))
        if platform_id is not None:
            stmt = stmt.where(Title.platforms.any(Platform.id == platform_id))
        if year is not None:
            stmt = stmt.where(Title.release_year == year)
        if rating_min is not None:
            stmt = stmt.where(Title.rating >= rating_min)
        if rating_max is not None:
            stmt = stmt.where(Title.rating <= rating_max)
        if language is not None:
            stmt = stmt.where(Title.language == language)

        total = (
            await self.session.execute(select(func.count()).select_from(stmt.subquery()))
        ).scalar_one()
        result = await self.session.execute(
            stmt.options(
                selectinload(Title.genres),
                selectinload(Title.platforms),
            ).order_by(self._order(sort))
        )
        return result.scalars().all(), total

    async def create(
        self,
        data: dict,
        genre_ids: Optional[List[int]] = None,
        platform_ids: Optional[List[int]] = None,
    ) -> Title:
        title = Title(**data)
        self.session.add(title)
        await self.session.flush()
        if genre_ids:
            for gid in genre_ids:
                self.session.add(TitleGenre(title_id=title.id, genre_id=gid))
        if platform_ids:
            for pid in platform_ids:
                platform = await self.session.get(Platform, pid)
                if platform is not None:
                    self.session.add(
                        TitlePlatform(title_id=title.id, platform_id=platform.id, availability="unknown")
                    )
        await self.session.flush()
        await self.session.commit()
        return await self.get_by_id(title.id)

    async def update(
        self,
        title_id: int,
        data: dict,
        genre_ids: Optional[List[int]] = None,
        platform_ids: Optional[List[int]] = None,
    ) -> Optional[Title]:
        result = await self.session.execute(select(Title).where(Title.id == title_id))
        title = result.scalar_one_or_none()
        if title is None:
            return None
        for key, value in data.items():
            setattr(title, key, value)
        if genre_ids is not None:
            await self.session.execute(
                delete_stmt().where(TitleGenre.title_id == title.id)
            )
            for gid in genre_ids:
                self.session.add(TitleGenre(title_id=title.id, genre_id=gid))
        if platform_ids is not None:
            await self.session.execute(
                delete_stmt().where(TitlePlatform.title_id == title.id)
            )
            for pid in platform_ids:
                platform = await self.session.get(Platform, pid)
                if platform is not None:
                    self.session.add(
                        TitlePlatform(title_id=title.id, platform_id=platform.id, availability="unknown")
                    )
        await self.session.flush()
        await self.session.commit()
        return await self.get_by_id(title.id)

    async def delete(self, title_id: int) -> bool:
        result = await self.session.execute(select(Title).where(Title.id == title_id))
        title = result.scalar_one_or_none()
        if title is None:
            return False
        await self.session.delete(title)
        await self.session.flush()
        await self.session.commit()
        return True
