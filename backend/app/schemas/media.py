"""
Pydantic-схемы медиа-контента.

Содержит DTO для:
  - чтения жанра (`GenreRead`);
  - чтения медиа-объекта из БД (`MediaRead`) с вложенными жанрами;
  - результата поиска в TMDB (`TMDBMediaSearchResult`) для GUI.
"""
from datetime import date
from typing import Optional, List
from pydantic import BaseModel, ConfigDict


class GenreRead(BaseModel):
    """Жанр медиа-объекта."""
    genre_id: int
    tmdb_genre_id: int
    genre_name: str

    model_config = ConfigDict(from_attributes=True)


class MediaRead(BaseModel):
    """Медиа-объект из локальной БД."""
    media_id: int
    tmdb_id: int
    media_type_id: int
    type_name: Optional[str] = None
    title: str
    original_title: Optional[str] = None
    release_date: Optional[date] = None
    duration_minutes: Optional[int] = None
    overview: Optional[str] = None
    poster_path: Optional[str] = None
    genres: List[GenreRead] = []

    model_config = ConfigDict(from_attributes=True)


class TMDBMediaSearchResult(BaseModel):
    """Результат быстрого поиска из TMDB для отображения в GUI."""
    tmdb_id: int
    media_type: str  # "movie" или "tv"
    title: str
    original_title: Optional[str] = None
    release_date: Optional[str] = None
    overview: Optional[str] = None
    poster_path: Optional[str] = None
    vote_average: Optional[float] = None