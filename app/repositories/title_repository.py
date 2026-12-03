from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from sqlalchemy.orm import selectinload, joinedload
from typing import List, Optional, Dict, Any

from app.database.base import Base
from app.models.title import Title
from app.models.genre import Genre
from app.models.platform import Platform
from app.services.cache_service import CacheService


class TitleRepository:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.model = Title
        self.cache = CacheService()

    async def get_by_id(self, title_id: int) -> Optional[Title]:
        """Get title by ID."""
        cache_key = f"title:{title_id}"
        cached = await self.cache.get(cache_key)
        if cached:
            from app.schemas.title import TitleRead
            return TitleRead.model_validate_json(cached)
        result = await self.session.execute(
            select(self.model).where(self.model.id == title_id)
        )
        title = result.scalar_one_or_none()
        if title:
            await self.cache.set(cache_key, title.model_dump_json(), expire_seconds=300)
        return title

    async def get_all(
        self, skip: int = 0, limit: int = 100
    ) -> List[Title]:
        """Get all titles with pagination."""
        result = await self.session.execute(
            select(self.model).offset(skip).limit(limit)
        )
        return result.scalars().all()

    async def _build_search_stmt(
        self,
        query: str,
        genre_id: Optional[int],
        platform_id: Optional[int],
        release_year_min: Optional[int],
        release_year_max: Optional[int],
        rating_min: Optional[float],
        rating_max: Optional[float],
    ):
        """Build the search statement with filters."""
        stmt = select(self.model)
        
        if query:
            stmt = stmt.where(
                self.model.title.ilike(f"%{query}%")
                | self.model.original_title.ilike(f"%{query}%")
            )
        
        if genre_id is not None:
            stmt = stmt.join(self.model.genre).where(Genre.id == genre_id)
        
        if platform_id is not None:
            stmt = stmt.join(self.model.platform).where(Platform.id == platform_id)
        
        if release_year_min is not None:
            stmt = stmt.where(self.model.release_year >= release_year_min)
        
        if release_year_max is not None:
            stmt = stmt.where(self.model.release_year <= release_year_max)
        
        if rating_min is not None:
            stmt = stmt.where(self.model.rating >= rating_min)
        
        if rating_max is not None:
            stmt = stmt.where(self.model.rating <= rating_max)
        
        stmt = stmt.options(
            joinedload(self.model.genre), joinedload(self.model.platform)
        )
        
        return stmt

    async def search_advanced(
        self,
        query: str = "",
        genre_id: Optional[int] = None,
        platform_id: Optional[int] = None,
        release_year_min: Optional[int] = None,
        release_year_max: Optional[int] = None,
        rating_min: Optional[float] = None,
        rating_max: Optional[float] = None,
    ) -> List[Title]:
        """Advanced search with multiple filters and cache support."""
        cache_key = f"search_advanced:{query}:{genre_id}:{platform_id}:{release_year_min}:{release_year_max}:{rating_min}:{rating_max}"
        cached = await self.cache.get(cache_key)
        if cached:
            ids = [int(tid) for tid in cached.split(",") if tid]
            return [Title(id=tid) for tid in ids] if ids else []
        
        stmt = await self._build_search_stmt(
            query=query,
            genre_id=genre_id,
            platform_id=platform_id,
            release_year_min=release_year_min,
            release_year_max=release_year_max,
            rating_min=rating_min,
            rating_max=rating_max,
        )
        
        result = await self.session.execute(stmt)
        titles = result.scalars().unique().all()
        
        await self.cache.set(cache_key, ",".join(str(t.id) for t in titles), expire_seconds=300)
        return titles

    async def search(
        self,
        query: str = "",
        genre_id: Optional[int] = None,
        platform_id: Optional[int] = None,
        release_year: Optional[int] = None,
    ) -> List[Title]:
        """Search titles with filters and cache support."""
        cache_key = f"search:{query}:{genre_id}:{platform_id}:{release_year}"
        cached = await self.cache.get(cache_key)
        if cached:
            ids = [int(tid) for tid in cached.split(",") if tid]
            return [Title(id=tid) for tid in ids] if ids else []
        
        stmt = select(self.model)
        
        if query:
            stmt = stmt.where(
                self.model.title.ilike(f"%{query}%")
                | self.model.original_title.ilike(f"%{query}%")
            )
        
        if genre_id is not None:
            stmt = stmt.join(self.model.genre).where(Genre.id == genre_id)
        
        if platform_id is not None:
            stmt = stmt.join(self.model.platform).where(Platform.id == platform_id)
        
        if release_year is not None:
            stmt = stmt.where(self.model.release_year == release_year)
        
        stmt = stmt.options(
            joinedload(self.model.genre), joinedload(self.model.platform)
        )
        
        result = await self.session.execute(stmt)
        titles = result.scalars().unique().all()
        
        await self.cache.set(cache_key, ",".join(str(t.id) for t in titles), expire_seconds=300)
        return titles
    
    async def create(self, title_data: Dict[str, Any]) -> Title:
        """Create a new title and invalidate search cache."""
        # Invalidate search caches since the dataset changed
        await self.cache.invalidate("search:*")
        genre_ids = title_data.pop("genre_ids", None)
        platform_ids = title_data.pop("platform_ids", None)
        title = self.model(**title_data)
        self.session.add(title)
        await self.session.flush()
        await self.session.commit()
        # Handle genre relationships
        if genre_ids:
            from sqlalchemy import select
            from app.models.genre import Genre
            for genre_id in genre_ids:
                genre = await self.session.get(Genre, genre_id)
                if genre:
                    title.genre.append(genre)
        # Handle platform relationships
        if platform_ids:
            from sqlalchemy import select
            from app.models.platform import Platform
            for platform_id in platform_ids:
                platform = await self.session.get(Platform, platform_id)
                if platform:
                    title.platform.append(platform)
        await self.cache.set(f"title:{title.id}", title.model_dump_json(), expire_seconds=300)
        return title

    async def update(self, title_id: int, title_data: Dict[str, Any]) -> Optional[Title]:
        """Update a title and invalidate relevant caches."""
        # Invalidate cache for this title and search caches
        await self.cache.invalidate(f"title:{title_id}")
        await self.cache.invalidate("search:*")
        result = await self.session.execute(
            select(self.model).where(self.model.id == title_id)
        )
        title = result.scalar_one_or_none()
        if title:
            for key, value in title_data.items():
                setattr(title, key, value)
            await self.session.flush()
            await self.session.commit()
            await self.cache.set(f"title:{title.id}", title.model_dump_json(), expire_seconds=300)
        return title
    
    async def search_advanced(
        self,
        query: str = "",
        genre_id: Optional[int] = None,
        platform_id: Optional[int] = None,
        release_year_min: Optional[int] = None,
        release_year_max: Optional[int] = None,
        rating_min: Optional[float] = None,
        rating_max: Optional[float] = None,
    ) -> List[Title]:
        """Advanced search with multiple filters."""
        stmt = select(self.model)
        
        if query:
            stmt = stmt.where(
                self.model.title.ilike(f"%{query}%")
                | self.model.original_title.ilike(f"%{query}%")
            )
        
        if genre_id is not None:
            stmt = stmt.join(self.model.genre).where(Genre.id == genre_id)
        
        if platform_id is not None:
            stmt = stmt.join(self.model.platform).where(Platform.id == platform_id)
        
        if release_year_min is not None:
            stmt = stmt.where(self.model.release_year >= release_year_min)
        
        if release_year_max is not None:
            stmt = stmt.where(self.model.release_year <= release_year_max)
        
        if rating_min is not None:
            stmt = stmt.where(self.model.rating >= rating_min)
        
        if rating_max is not None:
            stmt = stmt.where(self.model.rating <= rating_max)
        
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def get_genres(self) -> List[Genre]:
        """Get all genres."""
        result = await self.session.execute(select(Genre))
        return result.scalars().all()

    async def get_platforms(self) -> List[Platform]:
        """Get all platforms."""
        result = await self.session.execute(select(Platform))
        return result.scalars().all()