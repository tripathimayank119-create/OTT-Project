"""In-memory sliding-window rate limiter used for login/registration throttling."""

import time
from typing import Dict, List

from fastapi import HTTPException, Request, status

from app.core.config import settings


class RateLimiter:
    """Sliding-window rate limiter keyed by client identifier."""

    def __init__(self, max_requests: int, window_seconds: int):
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._hits: Dict[str, List[float]] = {}

    def check(self, key: str) -> bool:
        now = time.monotonic()
        cutoff = now - self.window_seconds
        hits = self._hits.setdefault(key, [])
        while hits and hits[0] <= cutoff:
            hits.pop(0)
        if len(hits) >= self.max_requests:
            return False
        hits.append(now)
        return True


def _client_key(request: Request) -> str:
    return request.client.host if request.client else "unknown"


def rate_limit_dependency(limiter: RateLimiter):
    """Build a FastAPI dependency that enforces a shared rate limiter per client."""

    async def dependency(request: Request) -> None:
        if not limiter.check(_client_key(request)):
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Too many requests",
            )

    return dependency


login_limiter = RateLimiter(settings.RATE_LIMIT_LOGIN, settings.RATE_LIMIT_LOGIN_WINDOW)
register_limiter = RateLimiter(settings.RATE_LIMIT_REGISTER, settings.RATE_LIMIT_REGISTER_WINDOW)

login_rate_limit = rate_limit_dependency(login_limiter)
register_rate_limit = rate_limit_dependency(register_limiter)
