"""Title endpoints."""

from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi import Query

from app.core.dependencies import get_admin, get_db
from app.schemas.title import TitleCreate, TitleRead, TitleUpdate
from app.services.title_service import TitleService

router = APIRouter(prefix="/titles", tags=["Titles"])


def get_title_service(session=Depends(get_db)) -> TitleService:
    return TitleService(session)


@router.post("/", status_code=status.HTTP_201_CREATED, response_model=TitleRead, dependencies=[Depends(get_admin)])
async def create_title(
    payload: TitleCreate,
    title_service: TitleService = Depends(get_title_service),
    genre_ids: Optional[List[int]] = Query(default=None),
    platform_ids: Optional[List[int]] = Query(default=None),
) -> TitleRead:
    """Create a new title (admin only)."""
    data = payload.model_dump(exclude_unset=True)
    result = await title_service.create_title(data, genre_ids=genre_ids, platform_ids=platform_ids)
    return TitleRead.model_validate(result)


@router.get("/", response_model=List[TitleRead])
async def list_titles(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    title_service: TitleService = Depends(get_title_service),
) -> List[TitleRead]:
    """List titles with pagination."""
    items, _total = await title_service.list_titles(skip=skip, limit=limit)
    return [TitleRead.model_validate(item) for item in items]


@router.get("/{title_id}", response_model=TitleRead)
async def get_title(title_id: int, title_service: TitleService = Depends(get_title_service)) -> TitleRead:
    """Get a title by ID."""
    item = await title_service.get_title(title_id)
    if item is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Title not found")
    return TitleRead.model_validate(item)


@router.put("/{title_id}", response_model=TitleRead, dependencies=[Depends(get_admin)])
async def update_title(
    title_id: int,
    payload: TitleUpdate,
    title_service: TitleService = Depends(get_title_service),
    genre_ids: Optional[List[int]] = Query(default=None),
    platform_ids: Optional[List[int]] = Query(default=None),
) -> TitleRead:
    """Update a title (admin only)."""
    data = payload.model_dump(exclude_unset=True)
    result = await title_service.update_title(title_id, data, genre_ids=genre_ids, platform_ids=platform_ids)
    if result is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Title not found")
    return TitleRead.model_validate(result)


@router.delete("/{title_id}", status_code=status.HTTP_204_NO_CONTENT, dependencies=[Depends(get_admin)])
async def delete_title(title_id: int, title_service: TitleService = Depends(get_title_service)) -> None:
    """Delete a title (admin only)."""
    deleted = await title_service.delete_title(title_id)
    if not deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Title not found")
