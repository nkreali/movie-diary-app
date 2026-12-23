"""
Сервис аналитики: обёртки над хранимыми функциями БД.

Формирует ответы для эндпоинта `/analytics` на основе:
  - `get_user_summary_stats(...)` — сводная статистика;
  - `get_top_genres_for_user(...)` — топ жанров;
  - прямого SQL-запроса по `reviews`/`diary_entries` — распределение оценок.

Экспортируется синглтон `analytics_service`.
"""
from datetime import date
from typing import Optional, List
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession
from app.schemas.analytics import (
    SummaryStatsRead,
    GenreStatsRead,
    RatingDistributionItem,
    FullAnalyticsResponse
)


class AnalyticsService:
    """Сервис вызова аналитических хранимых функций и процедур базы данных."""

    async def get_summary_stats(
        self, db: AsyncSession, user_id: int, from_date: Optional[date] = None, to_date: Optional[date] = None
    ) -> SummaryStatsRead:
        """Возвращает сводную статистику пользователя за период (или за всё время)."""
        # CAST явно задаёт тип DATE для psycopg v3 (иначе None вызывает AmbiguousParameter)
        query = text("""
            SELECT * FROM get_user_summary_stats(
                :u_id,
                CAST(:from_d AS DATE),
                CAST(:to_d AS DATE)
            );
        """)
        result = await db.execute(query, {"u_id": user_id, "from_d": from_date, "to_d": to_date})
        row = result.mappings().first()
        if not row:
            return SummaryStatsRead(
                total_entries=0, completed_movies=0, completed_tv_shows=0, total_duration_minutes=0, average_rating=None
            )
        return SummaryStatsRead(
            total_entries=row["total_entries"],
            completed_movies=row["completed_movies"],
            completed_tv_shows=row["completed_tv_shows"],
            total_duration_minutes=row["total_duration_minutes"],
            average_rating=float(row["average_rating"]) if row["average_rating"] else None
        )

    async def get_top_genres(
        self, db: AsyncSession, user_id: int, from_date: Optional[date] = None, to_date: Optional[date] = None, limit: int = 5
    ) -> List[GenreStatsRead]:
        """Возвращает топ жанров пользователя по количеству просмотров."""
        # CAST явно задаёт тип DATE для psycopg v3 (иначе None вызывает AmbiguousParameter)
        query = text("""
            SELECT * FROM get_top_genres_for_user(
                :u_id,
                CAST(:from_d AS DATE),
                CAST(:to_d AS DATE),
                :limit
            );
        """)
        result = await db.execute(query, {"u_id": user_id, "from_d": from_date, "to_d": to_date, "limit": limit})
        items = []
        for row in result.mappings().all():
            items.append(
                GenreStatsRead(
                    genre_id=row["genre_id"],
                    genre_name=row["genre_name"],
                    view_count=row["view_count"],
                    average_rating=float(row["average_rating"]) if row["average_rating"] else None
                )
            )
        return items

    async def get_rating_distribution(
        self, db: AsyncSession, user_id: int,
        from_date: Optional[date] = None, to_date: Optional[date] = None
    ) -> List[RatingDistributionItem]:
        """Возвращает распределение оценок пользователя по шкале 1–10 за период (или за всё время)."""
        # Динамическое формирование WHERE — единственный надёжный способ избежать
        # psycopg.errors.AmbiguousParameter при None-параметрах, поскольку
        # psycopg v3 не может вывести тип для (:param IS NULL OR column >= :param).
        conditions = ["de.user_id = :u_id", "r.rating IS NOT NULL"]
        params: dict = {"u_id": user_id}
        if from_date is not None:
            conditions.append("de.end_date >= :from_d")
            params["from_d"] = from_date
        if to_date is not None:
            conditions.append("de.end_date <= :to_d")
            params["to_d"] = to_date

        query = text(f"""
            SELECT r.rating, COUNT(r.review_id)::BIGINT AS rating_count
            FROM reviews r
            JOIN diary_entries de ON r.entry_id = de.entry_id
            WHERE {' AND '.join(conditions)}
            GROUP BY r.rating
            ORDER BY r.rating ASC;
        """)
        result = await db.execute(query, params)
        return [
            RatingDistributionItem(rating=row["rating"], rating_count=row["rating_count"])
            for row in result.mappings().all()
        ]

    async def get_full_analytics(
        self, db: AsyncSession, user_id: int, from_date: Optional[date] = None, to_date: Optional[date] = None
    ) -> FullAnalyticsResponse:
        """Формирует комплексный аналитический срез пользователя."""
        summary = await self.get_summary_stats(db, user_id, from_date, to_date)
        top_genres = await self.get_top_genres(db, user_id, from_date, to_date)
        ratings = await self.get_rating_distribution(db, user_id, from_date, to_date)
        return FullAnalyticsResponse(
            summary=summary,
            top_genres=top_genres,
            rating_distribution=ratings
        )


analytics_service = AnalyticsService()