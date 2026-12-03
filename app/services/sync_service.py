from typing import List, Dict, Any
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.repositories.title_repository import TitleRepository
from app.models.title import Title
from app.models.genre import Genre
from app.models.platform import Platform


class SyncService:
    """Background synchronization service for OTT platform data."""
    
    def __init__(self, session: AsyncSession):
        self.session = session
        self.title_repo = TitleRepository(session)
    
    async def sync_titles(self) -> Dict[str, Any]:
        """Sync titles from external OTT platforms."""
        # Get current titles count
        current_titles = await self.title_repo.get_all()
        
        # Simulate fetching from external OTT platforms
        # In a real implementation, this would call external APIs like Netflix, Hulu, etc.
        external_titles = [
            {"title": "Stranger Things", "original_title": "Stranger Things", "description": "A sci-fi horror series", "release_year": 2016, "rating": 8.7, "duration_minutes": 55, "is_featured": True, "genre_ids": [1, 2], "platform_ids": [1]},
            {"title": "The Crown", "original_title": "The Crown", "description": "Historical drama about the British royal family", "release_year": 2016, "rating": 8.6, "duration_minutes": 60, "is_featured": False, "genre_ids": [3], "platform_ids": [1]},
            {"title": "Squid Game", "original_title": "Squid Game", "description": "Survival game series", "release_year": 2021, "rating": 8.0, "duration_minutes": 60, "is_featured": True, "genre_ids": [2], "platform_ids": [2]},
        ]
        
        synced_count = 0
        for ext_title in external_titles:
            # Check if title already exists
            result = await self.session.execute(
                select(Title).where(Title.title == ext_title["title"])
            )
            existing = result.scalar_one_or_none()
            if existing:
                continue
            
            # Create new title
            title = Title(
                title=ext_title["title"],
                original_title=ext_title["original_title"],
                description=ext_title["description"],
                release_year=ext_title["release_year"],
                rating=ext_title["rating"],
                duration_minutes=ext_title["duration_minutes"],
                is_featured=ext_title["is_featured"],
            )
            self.session.add(title)
            await self.session.flush()
            
            # Handle genre relationships
            if ext_title.get("genre_ids"):
                for genre_id in ext_title["genre_ids"]:
                    genre = await self.session.get(Genre, genre_id)
                    if genre:
                        title.genre.append(genre)
            
            # Handle platform relationships
            if ext_title.get("platform_ids"):
                for platform_id in ext_title["platform_ids"]:
                    platform = await self.session.get(Platform, platform_id)
                    if platform:
                        title.platform.append(platform)
            
            synced_count += 1
        
        await self.session.commit()
        
        return {
            "synced": synced_count,
            "message": "Sync completed",
            "source": "external_ott_platforms",
        }
    
    async def force_sync(self) -> Dict[str, Any]:
        """Force full synchronization of all titles."""
        # Clear all titles and related data
        await self.session.execute(select(Title).delete())
        await self.session.flush()
        await self.session.commit()
        
        # Simulate fetching from external OTT platforms
        external_titles = [
            {"title": "Stranger Things", "original_title": "Stranger Things", "description": "A sci-fi horror series", "release_year": 2016, "rating": 8.7, "duration_minutes": 55, "is_featured": True, "genre_ids": [1, 2], "platform_ids": [1]},
            {"title": "The Crown", "original_title": "The Crown", "description": "Historical drama about the British royal family", "release_year": 2016, "rating": 8.6, "duration_minutes": 60, "is_featured": False, "genre_ids": [3], "platform_ids": [1]},
            {"title": "Squid Game", "original_title": "Squid Game", "description": "Survival game series", "release_year": 2021, "rating": 8.0, "duration_minutes": 60, "is_featured": True, "genre_ids": [2], "platform_ids": [2]},
            {"title": "Wednesday", "original_title": "Wednesday", "description": "Mysterious teenager at Nevermore Academy", "release_year": 2022, "rating": 8.1, "duration_minutes": 60, "is_featured": False, "genre_ids": [1], "platform_ids": [3]},
            {"title": "Bridgerton", "original_title": "Bridgerton", "description": "Romantic drama in Regency era London", "release_year": 2020, "rating": 7.3, "duration_minutes": 60, "is_featured": True, "genre_ids": [3], "platform_ids": [1]},
        ]
        
        synced_count = 0
        for ext_title in external_titles:
            # Create new title
            title = Title(
                title=ext_title["title"],
                original_title=ext_title["original_title"],
                description=ext_title["description"],
                release_year=ext_title["release_year"],
                rating=ext_title["rating"],
                duration_minutes=ext_title["duration_minutes"],
                is_featured=ext_title["is_featured"],
            )
            self.session.add(title)
            await self.session.flush()
            
            # Handle genre relationships
            if ext_title.get("genre_ids"):
                for genre_id in ext_title["genre_ids"]:
                    genre = await self.session.get(Genre, genre_id)
                    if genre:
                        title.genre.append(genre)
            
            # Handle platform relationships
            if ext_title.get("platform_ids"):
                for platform_id in ext_title["platform_ids"]:
                    platform = await self.session.get(Platform, platform_id)
                    if platform:
                        title.platform.append(platform)
            
            synced_count += 1
        
        await self.session.commit()
        
        return {
            "synced": synced_count,
            "message": "Force sync completed",
            "source": "external_ott_platforms",
        }