"""
Модуль API для интеграции с внешней базой TMDB.

Предоставляет эндпоинты для:
  - поиска фильмов и сериалов в TMDB (единый multi-поиск);
  - получения списка популярного контента за неделю.

Запросы к TMDB выполняются через сервисный слой `tmdb_client`, который
инкапсулирует работу с внешним HTTP-API, обработку ошибок и преобразование
ответов в схемы `TMDBMediaSearchResult`.
"""
from typing import List
from fastapi import APIRouter, Query
from app.schemas.media import TMDBMediaSearchResult
from app.services.tmdb_client import tmdb_client

# Роутер для интеграции с TMDB.
# Префикс "/tmdb" и тег "TMDB Media" используются для группировки
# эндпоинтов в документации OpenAPI.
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