"""API v1 router aggregation."""

from fastapi import APIRouter

from app.api.v1.endpoints import auth as auth_endpoints
from app.api.v1.endpoints import genres as genres_endpoints
from app.api.v1.endpoints import health as health_endpoints
from app.api.v1.endpoints import platforms as platforms_endpoints
from app.api.v1.endpoints import search as search_endpoints
from app.api.v1.endpoints import sync as sync_endpoints
from app.api.v1.endpoints import titles as titles_endpoints
from app.api.v1.endpoints import users as users_endpoints

api_router = APIRouter(prefix="/api/v1")

api_router.include_router(auth_endpoints.router)
api_router.include_router(users_endpoints.router)
api_router.include_router(titles_endpoints.router)
api_router.include_router(genres_endpoints.router)
api_router.include_router(platforms_endpoints.router)
api_router.include_router(search_endpoints.router)
api_router.include_router(sync_endpoints.router)
api_router.include_router(health_endpoints.router)


def include_routers(app) -> None:
    """Include all API routers into the FastAPI app."""
    app.include_router(api_router)
