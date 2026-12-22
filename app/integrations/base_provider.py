"""Provider abstraction and external data schemas."""

from abc import ABC, abstractmethod
from typing import List, Optional

from pydantic import BaseModel


class ProviderError(Exception):
    """Base error for provider failures."""


class ExternalTitle(BaseModel):
    external_id: str
    title: str
    description: Optional[str] = None
    release_year: Optional[int] = None
    rating: Optional[float] = None
    poster_url: Optional[str] = None
    backdrop_url: Optional[str] = None
    language: Optional[str] = None
    content_type: str = "movie"


class ExternalMovieDetails(ExternalTitle):
    pass


class ExternalTVShow(ExternalTitle):
    content_type: str = "tv"


class ExternalGenre(BaseModel):
    external_id: str
    name: str
    slug: str


class BaseProvider(ABC):
    """Abstract interface implemented by all data providers."""

    @abstractmethod
    async def fetch_popular_movies(self) -> List[ExternalMovieDetails]:
        """Fetch popular movies."""

    @abstractmethod
    async def fetch_trending_movies(self) -> List[ExternalMovieDetails]:
        """Fetch trending movies."""

    @abstractmethod
    async def fetch_movie_details(self, external_id: str) -> ExternalMovieDetails:
        """Fetch details for a movie."""

    @abstractmethod
    async def fetch_tv_shows(self) -> List[ExternalTVShow]:
        """Fetch TV shows."""

    @abstractmethod
    async def fetch_tv_details(self, external_id: str) -> ExternalTVShow:
        """Fetch details for a TV show."""

    @abstractmethod
    async def fetch_genres(self) -> List[ExternalGenre]:
        """Fetch genres."""
