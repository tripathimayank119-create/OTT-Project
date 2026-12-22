"""Title schemas."""

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field


class TitleBase(BaseModel):
    title: str = Field(min_length=1, max_length=255)
    external_id: Optional[str] = Field(default=None, max_length=255)
    description: Optional[str] = Field(default=None, max_length=5000)
    content_type: str = Field(default="movie", pattern="^(movie|tv)$")
    release_year: Optional[int] = Field(default=None, ge=1900, le=2100)
    rating: Optional[float] = Field(default=None, ge=0, le=10)
    poster_url: Optional[str] = Field(default=None, max_length=512)
    backdrop_url: Optional[str] = Field(default=None, max_length=512)
    language: Optional[str] = Field(default=None, max_length=50)


class TitleCreate(TitleBase):
    pass


class TitleUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=1, max_length=255)
    description: Optional[str] = Field(default=None, max_length=5000)
    content_type: Optional[str] = Field(default=None, pattern="^(movie|tv)$")
    release_year: Optional[int] = Field(default=None, ge=1900, le=2100)
    rating: Optional[float] = Field(default=None, ge=0, le=10)
    poster_url: Optional[str] = Field(default=None, max_length=512)
    backdrop_url: Optional[str] = Field(default=None, max_length=512)
    language: Optional[str] = Field(default=None, max_length=50)


class TitleRead(BaseModel):
    id: int
    external_id: Optional[str] = None
    title: str
    description: Optional[str] = None
    content_type: str
    release_year: Optional[int] = None
    rating: Optional[float] = None
    poster_url: Optional[str] = None
    backdrop_url: Optional[str] = None
    language: Optional[str] = None
    genre_ids: List[int] = Field(default_factory=list)
    platform_ids: List[int] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class GenreRef(BaseModel):
    id: int
    name: str


class PlatformRef(BaseModel):
    id: int
    name: str
    slug: str


class TitleDetail(TitleRead):
    genres: List[GenreRef] = Field(default_factory=list)
    platforms: List[PlatformRef] = Field(default_factory=list)
