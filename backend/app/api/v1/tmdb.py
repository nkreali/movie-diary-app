from typing import List
from fastapi import APIRouter, Query
from app.schemas.media import TMDBMediaSearchResult
from app.services.tmdb_client import tmdb_client

router = APIRouter(prefix="/tmdb", tags=["TMDB Media"])


@router.get("/search", response_model=List[TMDBMediaSearchResult], summary="Поиск фильмов и сериалов в TMDB")
async def search_tmdb(
    query: str = Query(..., min_length=1, description="Поисковый запрос (например: Матрица)"),
    page: int = Query(1, ge=1, description="Номер страницы пагинации")
):
    """Единый поиск контента во внешней базе TMDB."""
    return await tmdb_client.search_multi(query=query, page=page)


@router.get("/trending", response_model=List[TMDBMediaSearchResult], summary="Популярное за неделю")
async def get_trending_tmdb():
    """Получение списка популярных фильмов и сериалов для стартовой витрины."""
    return await tmdb_client.get_trending()