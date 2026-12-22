"""Platform schemas."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class PlatformBase(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    slug: str = Field(min_length=1, max_length=100)
    logo_url: Optional[str] = Field(default=None, max_length=512)
    website_url: Optional[str] = Field(default=None, max_length=512)


class PlatformCreate(PlatformBase):
    pass


class PlatformRead(BaseModel):
    id: int
    name: str
    slug: str
    logo_url: Optional[str] = None
    website_url: Optional[str] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class PlatformUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=100)
    slug: Optional[str] = Field(default=None, min_length=1, max_length=100)
    logo_url: Optional[str] = Field(default=None, max_length=512)
    website_url: Optional[str] = Field(default=None, max_length=512)
