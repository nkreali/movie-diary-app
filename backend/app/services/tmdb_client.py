"""
Асинхронный HTTP-клиент TMDB API v3.

Инкапсулирует:
  - подготовку аутентификации (поддержка ключа v3 `api_key` и Bearer-токена v4);
  - базовый `_request` с обработкой кодов 401/404 и сетевых ошибок;
  - высокоуровневые методы: `search_multi`, `get_movie_details`,
    `get_tv_details`, `get_trending`.

Ответы нормализуются в схему `TMDBMediaSearchResult`.
Экспортируется синглтон `tmdb_client`.
"""
from typing import Any, Dict, List, Optional
import httpx
from fastapi import HTTPException, status
from app.config import settings
from app.schemas.media import TMDBMediaSearchResult


class TMDBClient:
    """Асинхронный HTTP-клиент для взаимодействия с The Movie Database API v3."""

    BASE_URL = "https://api.themoviedb.org/3"

    def __init__(self) -> None:
        """Инициализирует клиент, очищая `settings.TMDB_API_KEY` от пробелов и случайных кавычек.

        Attributes:
            api_key (str): Ключ/токен TMDB (v3 или v4).
        """
        raw_key = settings.TMDB_API_KEY or ""
        self.api_key = raw_key.strip().strip("'\"")

    def _prepare_auth(self, extra_params: Optional[Dict[str, Any]] = None):
        """Подготовка заголовков и параметров для аутентификации в TMDB."""
        params = {"language": "ru-RU"}
        if extra_params:
            params.update(extra_params)

        headers = {
            "accept": "application/json"
        }

        # Если передан длинный токен v4 (JWT, начинается с eyJ)
        if self.api_key.startswith("ey") or len(self.api_key) > 40:
            headers["Authorization"] = f"Bearer {self.api_key}"
        else:
            # Если передан стандартный 32-значный ключ API v3
            params["api_key"] = self.api_key

        return headers, params

    async def _request(self, endpoint: str, params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Базовый метод выполнения асинхронного запроса к TMDB."""
        if not self.api_key or self.api_key == "your_tmdb_api_key_v3_here":
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="TMDB API ключ не настроен в файле .env"
            )

        url = f"{self.BASE_URL}{endpoint}"
        headers, query_params = self._prepare_auth(params)

        async with httpx.AsyncClient(timeout=10.0) as client:
            try:
                response = await client.get(url, headers=headers, params=query_params)
                if response.status_code == 401:
                    raise HTTPException(
                        status_code=status.HTTP_401_UNAUTHORIZED,
                        detail="Неверный ключ TMDB API (проверьте значение в .env)"
                    )
                if response.status_code == 404:
                    raise HTTPException(
                        status_code=status.HTTP_404_NOT_FOUND,
                        detail="Запрашиваемый медиаконтент не найден в TMDB"
                    )
                response.raise_for_status()
                return response.json()
            except httpx.RequestError as exc:
                raise HTTPException(
                    status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                    detail=f"Ошибка соединения с сервисом TMDB: {str(exc)}"
                )

    async def search_multi(self, query: str, page: int = 1) -> List[TMDBMediaSearchResult]:
        """Выполняет поиск фильмов и сериалов по строке запроса."""
        data = await self._request("/search/multi", {"query": query, "page": page})
        results: List[TMDBMediaSearchResult] = []

        for item in data.get("results", []):
            media_type = item.get("media_type")
            if media_type not in ("movie", "tv"):
                continue

            title = item.get("title") if media_type == "movie" else item.get("name")
            orig_title = item.get("original_title") if media_type == "movie" else item.get("original_name")
            release_date = item.get("release_date") if media_type == "movie" else item.get("first_air_date")

            if not title:
                continue

            results.append(
                TMDBMediaSearchResult(
                    tmdb_id=item["id"],
                    media_type=media_type,
                    title=title,
                    original_title=orig_title,
                    release_date=release_date if release_date else None,
                    overview=item.get("overview"),
                    poster_path=item.get("poster_path"),
                    vote_average=item.get("vote_average")
                )
            )

        return results

    async def get_movie_details(self, tmdb_id: int) -> Dict[str, Any]:
        """Возвращает расширенную информацию о фильме (хронометраж, жанры)."""
        return await self._request(f"/movie/{tmdb_id}")

    async def get_tv_details(self, tmdb_id: int) -> Dict[str, Any]:
        """Возвращает расширенную информацию о сериале."""
        return await self._request(f"/tv/{tmdb_id}")

    async def get_trending(self, time_window: str = "week") -> List[TMDBMediaSearchResult]:
        """Возвращает список популярных фильмов и сериалов недели."""
        data = await self._request(f"/trending/all/{time_window}")
        results: List[TMDBMediaSearchResult] = []

        for item in data.get("results", []):
            media_type = item.get("media_type")
            if media_type not in ("movie", "tv"):
                continue

            title = item.get("title") if media_type == "movie" else item.get("name")
            orig_title = item.get("original_title") if media_type == "movie" else item.get("original_name")
            release_date = item.get("release_date") if media_type == "movie" else item.get("first_air_date")

            if not title:
                continue

            results.append(
                TMDBMediaSearchResult(
                    tmdb_id=item["id"],
                    media_type=media_type,
                    title=title,
                    original_title=orig_title,
                    release_date=release_date if release_date else None,
                    overview=item.get("overview"),
                    poster_path=item.get("poster_path"),
                    vote_average=item.get("vote_average")
                )
            )

        return results


tmdb_client = TMDBClient()