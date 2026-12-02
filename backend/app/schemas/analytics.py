"""
Pydantic-схемы аналитики и отчётов.

Отражают структуру ответов хранимых функций БД:
  - `SummaryStatsRead` — ответ `get_user_summary_stats`;
  - `GenreStatsRead` — строка ответа `get_top_genres_for_user`;
  - `RatingDistributionItem` — элемент гистограммы распределения оценок;
  - `FullAnalyticsResponse` — сводный ответ эндпоинта `/analytics`.
"""
from typing import Optional, List
from pydantic import BaseModel


class SummaryStatsRead(BaseModel):
    """Ответ аналитической функции get_user_summary_stats."""
    total_entries: int
    completed_movies: int
    completed_tv_shows: int
    total_duration_minutes: int
    average_rating: Optional[float] = None


class GenreStatsRead(BaseModel):
    """Строка ответа аналитической функции get_top_genres_for_user."""
    genre_id: int
    genre_name: str
    view_count: int
    average_rating: Optional[float] = None


class RatingDistributionItem(BaseModel):
    """Элемент гистограммы распределения оценок (1-10)."""
    rating: int
    rating_count: int


class FullAnalyticsResponse(BaseModel):
    """Сводный аналитический срез для вкладки 'Аналитика' в PyQt6."""
    summary: SummaryStatsRead
    top_genres: List[GenreStatsRead]
    rating_distribution: List[RatingDistributionItem]