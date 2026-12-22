"""Title service with caching."""

from typing import List, Optional, Tuple

from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.title_repository import TitleRepository
from app.services.cache_service import get_cache_service
from app.schemas.title import TitleRead


def title_to_dict(title) -> dict:
    """Serialize a Title ORM object to a dict compatible with TitleRead."""
    return {
        "id": title.id,
        "external_id": title.external_id,
        "title": title.title,
        "description": title.description,
        "content_type": title.content_type,
        "release_year": title.release_year,
        "rating": float(title.rating) if title.rating is not None else None,
        "poster_url": title.poster_url,
        "backdrop_url": title.backdrop_url,
        "language": title.language,
        "genre_ids": [g.id for g in title.genres],
        "platform_ids": [p.id for p in title.platforms],
        "created_at": title.created_at,
        "updated_at": title.updated_at,
    }


class TitleService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.title_repo = TitleRepository(session)
        self.cache = get_cache_service()

    async def invalidate(self, title_id: Optional[int] = None) -> None:
        """Invalidate cached title details and search results."""
        if title_id is not None:
            await self.cache.invalidate(f"title:{title_id}")
        await self.cache.invalidate("search:*")

    async def create_title(
        self,
        data: dict,
        genre_ids: Optional[List[int]] = None,
        platform_ids: Optional[List[int]] = None,
    ) -> dict:
        title = await self.title_repo.create(data, genre_ids=genre_ids, platform_ids=platform_ids)
        await self.invalidate(title.id)
        return title_to_dict(title)

    async def get_title(self, title_id: int) -> Optional[dict]:
        cached = await self.cache.get(f"title:{title_id}")
        if cached is not None:
            return cached
        title = await self.title_repo.get_by_id(title_id)
        if title is None:
            return None
        data = title_to_dict(title)
        await self.cache.set(f"title:{title_id}", data, expire_seconds=300)
        return data

    async def list_titles(self, skip: int = 0, limit: int = 100) -> Tuple[List[dict], int]:
        titles, total = await self.title_repo.list(skip=skip, limit=limit)
        return [title_to_dict(t) for t in titles], total

    async def update_title(
        self,
        title_id: int,
        data: dict,
        genre_ids: Optional[List[int]] = None,
        platform_ids: Optional[List[int]] = None,
    ) -> Optional[dict]:
        title = await self.title_repo.update(title_id, data, genre_ids=genre_ids, platform_ids=platform_ids)
        if title is None:
            return None
        await self.invalidate(title.id)
        await self.cache.set(f"title:{title_id}", title_to_dict(title), expire_seconds=300)
        return title_to_dict(title)

    async def delete_title(self, title_id: int) -> bool:
        deleted = await self.title_repo.delete(title_id)
        if deleted:
            await self.invalidate(title_id)
        return deleted
