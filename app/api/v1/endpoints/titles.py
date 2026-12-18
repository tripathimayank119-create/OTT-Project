from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List, Dict, Any

from app.database.session import get_session
from app.models.title import Title
from app.schemas.title import TitleRead, TitleCreate, TitleUpdate, GenreRead, PlatformRead
from app.repositories.title_repository import TitleRepository
from app.schemas.user import UserCreate
from app.utils.pagination import PaginationParams, paginate

router = APIRouter(prefix="/titles", tags=["Titles"])


@router.post(
    "/", response_model=TitleRead, status_code=status.HTTP_201_CREATED
)
async def create_title(
    title_data: TitleCreate,
    session: AsyncSession = Depends(get_session),
) -> TitleRead:
    """Create a new title (movie/TV show)."""
    repo = TitleRepository(session)
    title = await repo.create(title_data.model_dump(by_alias=True))
    
    await session.refresh(title)
    return title


@router.get("/", response_model=List[TitleRead])
async def list_titles(
    pagination: PaginationParams = Depends(),
    session: AsyncSession = Depends(get_session),
) -> List[TitleRead]:
    """List all titles with pagination."""
    repo = TitleRepository(session)
    titles = await repo.get_all(skip=pagination.skip, limit=pagination.limit)
    return titles


@router.get("/{title_id}", response_model=TitleRead)
async def get_title(
    title_id: int,
    session: AsyncSession = Depends(get_session),
) -> TitleRead:
    """Get a title by ID."""
    repo = TitleRepository(session)
    title = await repo.get_by_id(title_id)
    if not title:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Title not found",
        )
    return title


@router.put("/{title_id}", response_model=TitleRead)
async def update_title(
    title_id: int,
    title_data: TitleUpdate,
    session: AsyncSession = Depends(get_session),
) -> TitleRead:
    """Update an existing title."""
    repo = TitleRepository(session)
    payload = title_data.model_dump(exclude_unset=True, by_alias=True)
    title = await repo.update(title_id, payload)
    if not title:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Title not found",
        )
    refreshed = await repo.get_by_id(title_id)
    return refreshed or title


@router.delete("/{title_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_title(
    title_id: int,
    session: AsyncSession = Depends(get_session),
) -> None:
    """Delete a title by ID."""
    repo = TitleRepository(session)
    deleted = await repo.delete(title_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Title not found",
        )