"""Redis cache service with namespaces, JSON serialization, metrics and circuit breaker."""

import json
import logging
import time
from typing import Any, Optional

import redis.asyncio as aioredis

from app.core.config import settings

logger = logging.getLogger(__name__)

DEFAULT_TTL = 300


class CacheService:
    """Async Redis-backed cache with graceful degradation and a circuit breaker.

    When Redis is unreachable, operations fail fast (short socket timeouts) and
    subsequent calls are skipped for a cooldown window instead of re-blocking.
    """

    def __init__(self, redis_client=None, namespace: str = "ott", cooldown_seconds: float = 5.0):
        self.redis = redis_client
        self.namespace = namespace
        self.hits = 0
        self.misses = 0
        self.errors = 0
        self.unavailable = False
        self.cooldown_seconds = cooldown_seconds
        self._open_until = 0.0
        if redis_client is None:
            self.redis = aioredis.from_url(
                settings.REDIS_URL,
                decode_responses=True,
                socket_connect_timeout=settings.REDIS_SOCKET_TIMEOUT,
                socket_timeout=settings.REDIS_SOCKET_TIMEOUT,
            )

    def key(self, key: str) -> str:
        """Prefix the key with the cache namespace."""
        return f"{self.namespace}:{key}"

    def _circuit_open(self) -> bool:
        return time.monotonic() < self._open_until

    def _record_failure(self) -> None:
        self.errors += 1
        self.unavailable = True
        self._open_until = time.monotonic() + self.cooldown_seconds

    def _record_success(self) -> None:
        self.unavailable = False
        self._open_until = 0.0

    async def get(self, key: str) -> Optional[Any]:
        """Get a JSON value from the cache."""
        if self._circuit_open():
            self.errors += 1
            return None
        try:
            raw = await self.redis.get(self.key(key))
        except Exception:
            self._record_failure()
            logger.warning("Redis get failed for key %s", key)
            return None
        self._record_success()
        if raw is None:
            self.misses += 1
            return None
        self.hits += 1
        try:
            return json.loads(raw)
        except (TypeError, ValueError):
            return None

    async def set(self, key: str, value: Any, expire_seconds: int = DEFAULT_TTL) -> bool:
        """Set a JSON-serializable value with a TTL."""
        if self._circuit_open():
            self.errors += 1
            return False
        try:
            data = json.dumps(value, default=str)
            await self.redis.set(self.key(key), data, ex=expire_seconds)
        except Exception:
            self._record_failure()
            logger.warning("Redis set failed for key %s", key)
            return False
        self._record_success()
        return True

    async def invalidate(self, pattern: str) -> bool:
        """Invalidate a key or all keys matching a glob pattern."""
        if self._circuit_open():
            self.errors += 1
            return False
        try:
            match = self.key(pattern)
            if "*" in pattern:
                keys = [k async for k in self.redis.scan_iter(match=match)]
            else:
                keys = [match]
            if keys:
                await self.redis.delete(*keys)
        except Exception:
            self._record_failure()
            logger.warning("Redis invalidate failed for pattern %s", pattern)
            return False
        self._record_success()
        return True

    def stats(self) -> dict:
        """Return cache hit/miss/error metrics."""
        total = self.hits + self.misses
        return {
            "hits": self.hits,
            "misses": self.misses,
            "errors": self.errors,
            "hit_rate": (self.hits / total) if total else 0.0,
            "circuit_open": self._circuit_open(),
        }

    async def close(self) -> None:
        if self.redis is not None:
            await self.redis.aclose()


def get_cache_service() -> CacheService:
    """Return a shared CacheService instance."""
    global _cache_service
    if _cache_service is None:
        _cache_service = CacheService()
    return _cache_service


_cache_service: Optional[CacheService] = None
