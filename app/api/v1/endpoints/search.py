"""Search endpoint."""

from typing import Dict

from fastapi import APIRouter, Depends, Query

from app.core.dependencies import get_db
from app.schemas.search import SearchParams, SearchResponse
from app.schemas.title import TitleRead
from app.services.search_service import SearchService

router = APIRouter(prefix="/search", tags=["Search"])


def get_search_service(session=Depends(get_db)) -> SearchService:
    return SearchService(session)


@router.get("/", response_model=SearchResponse)
async def search(params: SearchParams = Query(...), search_service: SearchService = Depends(get_search_service)) -> SearchResponse:
    """Advanced search with filters, sorting and pagination."""
    items, meta = await search_service.search(
        query=params.query,
        content_type=params.content_type,
        genre=params.genre,
        platform=params.platform,
        year=params.year,
        rating_min=params.rating_min,
        rating_max=params.rating_max,
        language=params.language,
        sort=params.sort,
        page=params.page,
        limit=params.limit,
    )
    return SearchResponse(
        items=[TitleRead.model_validate(item) for item in items],
        page=meta["page"],
        limit=meta["limit"],
        total=meta["total"],
        total_pages=meta["total_pages"],
    )
