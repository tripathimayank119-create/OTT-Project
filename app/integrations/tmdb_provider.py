"""TMDB provider implementation with retries and response validation."""

import asyncio
from typing import Any, Dict, List

import httpx

from app.core.config import settings
from app.integrations.base_provider import (
    BaseProvider,
    ExternalGenre,
    ExternalMovieDetails,
    ExternalTVShow,
    ProviderError,
)

TMDB_BASE_URL = "https://api.themoviedb.org/3"
MAX_ATTEMPTS = 3


def _slugify(name: str) -> str:
    return name.strip().lower().replace(" ", "-")


def _tmdb_to_title(item: Dict[str, Any], content_type: str) -> Dict[str, Any]:
    release_date = item.get("release_date") or item.get("first_air_date")
    release_year = None
    if release_date:
        try:
            release_year = int(release_date.split("-")[0])
        except (ValueError, IndexError):
            release_year = None
    genres = [g.get("id") for g in item.get("genres") or [] if g.get("id") is not None]
    return {
        "external_id": str(item["id"]),
        "title": item.get("title") or item.get("name") or "",
        "description": item.get("overview"),
        "release_year": release_year,
        "rating": item.get("vote_average"),
        "poster_url": item.get("poster_path"),
        "backdrop_url": item.get("backdrop_path"),
        "language": item.get("original_language"),
        "content_type": content_type,
        "genre_ids": genres,
    }


class TMDBProvider(BaseProvider):
    def __init__(self, api_key: str = "", timeout: int = 10):
        self.api_key = api_key or settings.TMDB_API_KEY
        self.timeout = timeout or settings.TMDB_TIMEOUT

    def _headers(self) -> Dict[str, str]:
        return {"Authorization": f"Bearer {self.api_key}"}

    async def _get_json(self, path: str, params: Dict[str, Any]) -> Any:
        last_exc: Optional[Exception] = None
        for attempt in range(MAX_ATTEMPTS):
            try:
                async with httpx.AsyncClient(timeout=self.timeout) as client:
                    resp = await client.get(f"{TMDB_BASE_URL}{path}", params=params, headers=self._headers())
                resp.raise_for_status()
                return resp.json()
            except (httpx.HTTPError, ValueError) as exc:
                last_exc = exc
                if attempt < MAX_ATTEMPTS - 1:
                    await asyncio.sleep(min(2 ** attempt, 8))
        raise ProviderError(f"TMDB request failed: {path}: {last_exc}")

    async def fetch_popular_movies(self) -> List[ExternalMovieDetails]:
        data = await self._get_json("/movie/popular", {"api_key": self.api_key})
        items = data.get("results", []) if isinstance(data, dict) else []
        return [ExternalMovieDetails(**_tmdb_to_title(item, "movie")) for item in items]

    async def fetch_trending_movies(self) -> List[ExternalMovieDetails]:
        data = await self._get_json("/movie/trending", {"api_key": self.api_key})
        items = data.get("results", []) if isinstance(data, dict) else []
        return [ExternalMovieDetails(**_tmdb_to_title(item, "movie")) for item in items]

    async def fetch_movie_details(self, external_id: str) -> ExternalMovieDetails:
        data = await self._get_json(f"/movie/{external_id}", {"api_key": self.api_key})
        return ExternalMovieDetails(**_tmdb_to_title(data, "movie"))

    async def fetch_tv_shows(self) -> List[ExternalTVShow]:
        data = await self._get_json("/tv/popular", {"api_key": self.api_key})
        items = data.get("results", []) if isinstance(data, dict) else []
        return [ExternalTVShow(**_tmdb_to_title(item, "tv")) for item in items]

    async def fetch_tv_details(self, external_id: str) -> ExternalTVShow:
        data = await self._get_json(f"/tv/{external_id}", {"api_key": self.api_key})
        return ExternalTVShow(**_tmdb_to_title(data, "tv"))

    async def fetch_genres(self) -> List[ExternalGenre]:
        data = await self._get_json("/genre", {"api_key": self.api_key})
        items = data.get("results", []) if isinstance(data, dict) else []
        return [
            ExternalGenre(external_id=str(g["id"]), name=g["name"], slug=_slugify(g["name"]))
            for g in items
        ]
