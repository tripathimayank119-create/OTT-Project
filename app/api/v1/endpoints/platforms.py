"""Platform endpoints."""

from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi import Query

from app.core.dependencies import get_admin, get_db
from app.schemas.platform import PlatformCreate, PlatformRead
from app.services.platform_service import PlatformService

router = APIRouter(prefix="/platforms", tags=["Platforms"])


def get_platform_service(session=Depends(get_db)) -> PlatformService:
    return PlatformService(session)


@router.get("/", response_model=List[PlatformRead])
async def list_platforms(platform_service: PlatformService = Depends(get_platform_service)) -> List[PlatformRead]:
    """List all platforms."""
    platforms = await platform_service.list()
    return [PlatformRead.model_validate(p) for p in platforms]


@router.post("/", status_code=status.HTTP_201_CREATED, response_model=PlatformRead, dependencies=[Depends(get_admin)])
async def create_platform(payload: PlatformCreate, platform_service: PlatformService = Depends(get_platform_service)) -> PlatformRead:
    """Create a new platform (admin only)."""
    platform = await platform_service.create(payload.name, payload.slug, payload.logo_url, payload.website_url)
    return PlatformRead.model_validate(platform)
