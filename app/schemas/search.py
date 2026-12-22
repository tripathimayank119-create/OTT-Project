"""Advanced search schemas."""

from typing import List, Optional

from pydantic import BaseModel, Field

from .title import TitleRead


class SearchParams(BaseModel):
    query: Optional[str] = Field(default=None, max_length=255)
    content_type: Optional[str] = Field(default=None, pattern="^(movie|tv)$")
    genre: Optional[str] = Field(default=None, max_length=100)
    platform: Optional[str] = Field(default=None, max_length=100)
    year: Optional[int] = Field(default=None, ge=1900, le=2100)
    rating_min: Optional[float] = Field(default=None, ge=0, le=10)
    rating_max: Optional[float] = Field(default=None, ge=0, le=10)
    language: Optional[str] = Field(default=None, max_length=50)
    sort: Optional[str] = Field(default=None, pattern="^(rating|year|title)$")
    page: int = Field(default=1, ge=1)
    limit: int = Field(default=20, ge=1, le=100)


class PaginationMeta(BaseModel):
    page: int
    limit: int
    total: int
    total_pages: int


class SearchResponse(BaseModel):
    items: List[TitleRead]
    page: int
    limit: int
    total: int
    total_pages: int
