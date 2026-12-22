"""Advanced search service with normalized cache keys."""

import math
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.genre import Genre
from app.models.platform import Platform
from app.models.title import Title
from app.repositories.genre_repository import GenreRepository
from app.repositories.platform_repository import PlatformRepository
from app.repositories.title_repository import TitleRepository
from app.services.cache_service import get_cache_service
from app.services.title_service import title_to_dict


def build_search_cache_key(params: Dict[str, Any]) -> str:
    """Build a normalized cache key, e.g. search:genre=action:year=2024:page=1."""
    parts = [f"{k}={params[k]}" for k in sorted(params) if params.get(k) is not None]
    return "search:" + ":".join(parts)


class SearchService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.title_repo = TitleRepository(session)
        self.genre_repo = GenreRepository(session)
        self.platform_repo = PlatformRepository(session)
        self.cache = get_cache_service()

    async def _resolve_ids(
        self, genre: Optional[str], platform: Optional[str]
    ) -> Tuple[Optional[int], Optional[int]]:
        genre_id = None
        if genre is not None:
            g = await self.genre_repo.get_by_name(genre)
            if g is None:
                g = await self.genre_repo.get_by_slug(genre)
            if g is None:
                return None, None  # unknown genre -> no results
            genre_id = g.id
        platform_id = None
        if platform is not None:
            p = await self.platform_repo.get_by_slug(platform)
            if p is None:
                p = await self.platform_repo.get_by_name(platform)
            if p is None:
                return None, None
            platform_id = p.id
        return genre_id, platform_id

    async def search(
        self,
        query: Optional[str] = None,
        content_type: Optional[str] = None,
        genre: Optional[str] = None,
        platform: Optional[str] = None,
        year: Optional[int] = None,
        rating_min: Optional[float] = None,
        rating_max: Optional[float] = None,
        language: Optional[str] = None,
        sort: Optional[str] = None,
        page: int = 1,
        limit: int = 20,
    ) -> Tuple[List[dict], Dict[str, int]]:
        params: Dict[str, Any] = {
            "query": query,
            "content_type": content_type,
            "genre": genre,
            "platform": platform,
            "year": year,
            "rating_min": rating_min,
            "rating_max": rating_max,
            "language": language,
            "sort": sort,
            "page": page,
            "limit": limit,
        }
        cache_key = build_search_cache_key(params)
        cached = await self.cache.get(cache_key)
        if cached is not None:
            return cached["items"], cached["meta"]

        genre_id, platform_id = await self._resolve_ids(genre, platform)
        if genre is not None and genre_id is None:
            items: List[dict] = []
            meta = {"page": page, "limit": limit, "total": 0, "total_pages": 0}
            await self.cache.set(cache_key, {"items": items, "meta": meta}, expire_seconds=300)
            return items, meta
        if platform is not None and platform_id is None:
            items = []
            meta = {"page": page, "limit": limit, "total": 0, "total_pages": 0}
            await self.cache.set(cache_key, {"items": items, "meta": meta}, expire_seconds=300)
            return items, meta

        titles, total = await self.title_repo.search(
            query=query,
            content_type=content_type,
            genre_id=genre_id,
            platform_id=platform_id,
            year=year,
            rating_min=rating_min,
            rating_max=rating_max,
            language=language,
            sort=sort,
        )
        total_pages = math.ceil(total / limit) if total > 0 else 0
        items = [title_to_dict(t) for t in titles]
        meta = {"page": page, "limit": limit, "total": total, "total_pages": total_pages}
        await self.cache.set(cache_key, {"items": items, "meta": meta}, expire_seconds=300)
        return items, meta
