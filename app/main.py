"""Application entrypoint."""

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.routers import include_routers
from app.core.config import settings, validate_settings
from app.core.exceptions import register_exception_handlers
from app.core.logging import configure_logging
from app.middleware.logging import LoggingMiddleware
from app.middleware.request_id import RequestIDMiddleware


async def _create_tables_if_needed() -> None:
    """Create tables for SQLite dev/test runs or when explicitly enabled."""
    if not (settings.CREATE_TABLES_ON_STARTUP or settings.DATABASE_URL.startswith("sqlite")):
        return
    from app import models  # noqa: F401  (register metadata)
    from app.database.base import Base
    from app.database.session import engine

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup/shutdown hooks."""
    await _create_tables_if_needed()
    yield
    from app.database.session import dispose_engine

    await dispose_engine()


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    validate_settings()
    configure_logging()
    app = FastAPI(
        title=settings.APP_NAME,
        description="High-performance asynchronous OTT Content Aggregator API.",
        version="2.0.0",
        lifespan=lifespan,
    )
    app.add_middleware(RequestIDMiddleware)
    app.add_middleware(LoggingMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    include_routers(app)

    @app.get("/")
    async def root_health() -> dict:
        """Root health check."""
        return {"status": "healthy", "service": settings.APP_NAME}

    register_exception_handlers(app)

    # Serve the frontend SPA. Registered last so /api/* routes take precedence.
    frontend_dir = Path(__file__).resolve().parent.parent / "frontend"
    if frontend_dir.exists():
        from fastapi.staticfiles import StaticFiles

        app.mount("/", StaticFiles(directory=str(frontend_dir), html=True), name="frontend")

    return app


app = create_app()
