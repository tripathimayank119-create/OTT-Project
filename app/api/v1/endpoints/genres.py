from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List, Dict, Any

from app.database.session import get_session
from app.schemas.title import GenreRead, GenreCreate
from app.repositories.title_repository import TitleRepository

router = APIRouter(prefix="/genres", tags=["Genres"])


@router.get("/", response_model=List[GenreRead])
async def list_genres(
    session: AsyncSession = Depends(get_session),
) -> List[GenreRead]:
    """List all genres."""
    repo = TitleRepository(session)
    genres = await repo.get_genres()
    return genres


@router.post("/", response_model=GenreRead, status_code=status.HTTP_201_CREATED)
async def create_genre(
    genre_data: GenreCreate,
    session: AsyncSession = Depends(get_session),
) -> GenreRead:
    """Create a new genre."""
    repo = TitleRepository(session)
    genre = await repo.create_genre(genre_data.model_dump())
    if not genre:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Genre already exists",
        )
    return genre