"""Synchronization service: pull from the provider and upsert titles idempotently."""

from typing import Dict, List, Optional

from sqlalchemy.ext.asyncio import AsyncSession

from app.integrations.base_provider import ExternalGenre
from app.integrations.provider_factory import get_provider
from app.repositories.genre_repository import GenreRepository
from app.repositories.title_repository import TitleRepository


def image_url(path: Optional[str]) -> Optional[str]:
    if not path:
        return None
    if path.startswith("http"):
        return path
    return f"https://image.tmdb.org/t/p{path}"


class SyncService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.title_repo = TitleRepository(session)
        self.genre_repo = GenreRepository(session)
        self.provider = get_provider()

    async def _load_genres(self) -> Dict[str, int]:
        """Ensure external genres exist and return slug -> id."""
        external_genres = await self.provider.fetch_genres()
        slug_to_id: Dict[str, int] = {}
        for g in external_genres:
            existing = await self.genre_repo.get_by_slug(g.slug)
            if existing is None:
                existing = await self.genre_repo.create(g.name, g.slug)
            slug_to_id[g.slug] = existing.id
        return slug_to_id

    def _resolve_genre_ids(self, genre_ids: List[int], external_genres: List[ExternalGenre], slug_to_id: Dict[str, int]) -> List[int]:
        id_to_slug = {g.external_id: g.slug for g in external_genres}
        resolved = []
        for gid in genre_ids:
            slug = id_to_slug.get(str(gid))
            if slug is not None and slug in slug_to_id:
                resolved.append(slug_to_id[slug])
        return resolved

    async def _upsert_title(self, data: dict, genre_ids: List[int]) -> str:
        existing = await self.title_repo.get_by_external_id(data["external_id"])
        if existing is None:
            await self.title_repo.create(
                {
                    "external_id": data["external_id"],
                    "title": data["title"],
                    "description": data["description"],
                    "content_type": data["content_type"],
                    "release_year": data["release_year"],
                    "rating": data["rating"],
                    "poster_url": image_url(data.get("poster_url")),
                    "backdrop_url": image_url(data.get("backdrop_url")),
                    "language": data.get("language"),
                },
                genre_ids=genre_ids,
            )
            return "created"
        for attr in (
            "title",
            "description",
            "release_year",
            "rating",
            "poster_url",
            "backdrop_url",
            "language",
            "content_type",
        ):
            if attr in data:
                setattr(existing, attr, data[attr])
        await self.title_repo.update(existing.id, {}, genre_ids=genre_ids, platform_ids=None)
        return "updated"

    async def sync(self) -> Dict[str, int]:
        """Run a full synchronization from the configured provider."""
        if self.provider is None:
            return {"status": "skipped", "message": "No provider configured"}
        counts = {"movies": 0, "tv": 0, "genres": 0, "details": 0}
        external_genres = await self.provider.fetch_genres()
        slug_to_id = await self._load_genres()
        id_to_slug = {g.external_id: g.slug for g in external_genres}

        async def process(items, counter: str) -> None:
            for item in items:
                genre_ids = self._resolve_genre_ids(item.genre_ids, external_genres, slug_to_id)
                result = await self._upsert_title(item.model_dump(), genre_ids)
                if result == "created":
                    counts[counter] += 1

        movie_popular = await self.provider.fetch_popular_movies()
        movie_trending = await self.provider.fetch_trending_movies()
        tv_shows = await self.provider.fetch_tv_shows()

        await process(movie_popular, "movies")
        await process(movie_trending, "movies")
        await process(tv_shows, "tv")

        if movie_popular:
            try:
                detail = await self.provider.fetch_movie_details(movie_popular[0].external_id)
                await self._upsert_title(detail.model_dump(), [])
                counts["details"] += 1
            except Exception:
                pass

        counts["genres"] = len(external_genres)
        return counts
