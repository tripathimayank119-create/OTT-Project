"""Platform repository."""

from typing import List, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.platform import Platform


class PlatformRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_by_id(self, platform_id: int) -> Optional[Platform]:
        result = await self.session.execute(select(Platform).where(Platform.id == platform_id))
        return result.scalar_one_or_none()

    async def get_by_slug(self, slug: str) -> Optional[Platform]:
        result = await self.session.execute(select(Platform).where(Platform.slug == slug))
        return result.scalar_one_or_none()

    async def list(self) -> List[Platform]:
        result = await self.session.execute(select(Platform))
        return result.scalars().all()

    async def create(self, name: str, slug: str, logo_url: Optional[str] = None, website_url: Optional[str] = None) -> Platform:
        platform = Platform(name=name, slug=slug, logo_url=logo_url, website_url=website_url)
        self.session.add(platform)
        await self.session.flush()
        await self.session.commit()
        return platform

    async def delete(self, platform: Platform) -> None:
        await self.session.delete(platform)
        await self.session.flush()
        await self.session.commit()
