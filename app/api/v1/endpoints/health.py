"""Health endpoints."""

from fastapi import APIRouter, Depends

from app.core.dependencies import get_db  # noqa: F401

router = APIRouter(prefix="/health", tags=["Health"])


async def check_db() -> bool:
    from sqlalchemy import text

    from app.database.session import engine

    try:
        async with engine.connect() as conn:
            await conn.execute(text("select 1"))
        return True
    except Exception:
        return False


async def check_redis() -> bool:
    from app.services.cache_service import get_cache_service

    service = get_cache_service()
    try:
        pong = await service.redis.ping()
        return bool(pong)
    except Exception:
        return False


@router.get("/live")
async def live() -> dict:
    """Liveness probe."""
    return {"status": "alive"}


@router.get("/ready")
async def ready() -> dict:
    """Readiness probe: checks PostgreSQL and Redis."""
    db_ok = await check_db()
    redis_ok = await check_redis()
    return {"status": "ready" if db_ok and redis_ok else "unavailable", "database": db_ok, "redis": redis_ok}


@router.get("")
async def health() -> dict:
    """Overall health check."""
    db_ok = await check_db()
    redis_ok = await check_redis()
    return {
        "status": "healthy" if db_ok and redis_ok else "degraded",
        "database": db_ok,
        "redis": redis_ok,
    }
