from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List, Dict, Any

from app.database.session import get_session
from app.schemas.title import PlatformRead, PlatformCreate
from app.repositories.title_repository import TitleRepository

router = APIRouter(prefix="/platforms", tags=["Platforms"])


@router.get("/", response_model=List[PlatformRead])
async def list_platforms(
    session: AsyncSession = Depends(get_session),
) -> List[PlatformRead]:
    """List all OTT platforms."""
    repo = TitleRepository(session)
    platforms = await repo.get_platforms()
    return platforms


@router.post("/", response_model=PlatformRead, status_code=status.HTTP_201_CREATED)
async def create_platform(
    platform_data: PlatformCreate,
    session: AsyncSession = Depends(get_session),
) -> PlatformRead:
    """Create a new OTT platform."""
    repo = TitleRepository(session)
    platform = await repo.create_platform(platform_data.model_dump())
    if not platform:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Platform with this name or slug already exists",
        )
    return platform