"""Platform service."""

from typing import List, Optional

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ConflictError
from app.models.platform import Platform
from app.repositories.platform_repository import PlatformRepository


class PlatformService:
    def __init__(self, session: AsyncSession):
        self.platform_repo = PlatformRepository(session)

    async def list(self) -> List[Platform]:
        return await self.platform_repo.list()

    async def create(self, name: str, slug: str, logo_url: Optional[str] = None, website_url: Optional[str] = None) -> Platform:
        if await self.platform_repo.get_by_slug(slug) is not None:
            raise ConflictError("Platform slug already exists")
        platform = await self.platform_repo.create(name, slug, logo_url, website_url)
        return platform
