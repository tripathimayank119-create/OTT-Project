from typing import Optional, List, Any
import redis.asyncio as redis
import logging

from app.core.config import settings

logger = logging.getLogger(__name__)


class CacheService:
    """Redis cache service for search results and popular content."""
    
    def __init__(self):
        try:
            self.redis_client = redis.from_url(settings.REDIS_URL, decode_responses=True)
        except Exception:
            self.redis_client = None
    
    async def _ensure_redis(self) -> bool:
        """Check if Redis is available."""
        if self.redis_client is None:
            logger.warning("Redis not available, cache operations disabled")
            return False
        return True
    
    async def get(self, key: str) -> Optional[Any]:
        """Get value from cache."""
        await self._ensure_redis()
        try:
            val = await self.redis_client.get(key)
            if val is None:
                return None
            return val
        except Exception:
            logger.exception(f"Cache get failed for key: {key}")
            return None
    
    async def set(
        self, key: str, value: Any, expire_seconds: int = 300
    ) -> bool:
        """Set value in cache with expiration."""
        await self._ensure_redis()
        try:
            await self.redis_client.set(key, str(value), ex=expire_seconds)
            return True
        except Exception:
            logger.exception(f"Cache set failed for key: {key}")
            return False
    
    async def invalidate(self, key: str) -> bool:
        """Invalidate cache key or pattern using SCAN to avoid blocking Redis."""
        await self._ensure_redis()
        try:
            if "*" in key:
                async for k in self.redis_client.scan_iter(key):
                    await self.redis_client.delete(k)
                return True
            await self.redis_client.delete(key)
            return True
        except Exception:
            logger.exception(f"Cache invalidate failed for key: {key}")
            return False