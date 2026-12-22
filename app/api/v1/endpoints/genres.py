"""Genre endpoints."""

from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi import Query

from app.core.dependencies import get_admin, get_db
from app.schemas.genre import GenreCreate, GenreRead
from app.services.genre_service import GenreService

router = APIRouter(prefix="/genres", tags=["Genres"])


def get_genre_service(session=Depends(get_db)) -> GenreService:
    return GenreService(session)


@router.get("/", response_model=List[GenreRead])
async def list_genres(genre_service: GenreService = Depends(get_genre_service)) -> List[GenreRead]:
    """List all genres."""
    genres = await genre_service.list()
    return [GenreRead.model_validate(g) for g in genres]


@router.post("/", status_code=status.HTTP_201_CREATED, response_model=GenreRead, dependencies=[Depends(get_admin)])
async def create_genre(payload: GenreCreate, genre_service: GenreService = Depends(get_genre_service)) -> GenreRead:
    """Create a new genre (admin only)."""
    genre = await genre_service.create(payload.name, payload.slug)
    return GenreRead.model_validate(genre)
