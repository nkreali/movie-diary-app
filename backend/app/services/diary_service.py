"""
Сервис дневника: кэширование медиа из TMDB и управление записями.

Ключевые обязанности:
  - `get_or_create_media(...)` — найти локальный `Media` по `(tmdb_id, media_type)`
    или подтянуть полные метаданные из TMDB и сохранить (включая жанры);
  - `add_entry_via_procedure(...)` — добавить запись через хранимую процедуру
    `sp_add_diary_entry`;
  - `get_user_diary(...)` — выборка записей пользователя с фильтром по статусу.

Экспортируется синглтон `diary_service`.
"""
from datetime import date
from typing import Optional, List
from sqlalchemy import select, text
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import HTTPException, status
from app.models.media import Media, MediaType, Genre, MediaGenre
from app.models.diary import DiaryEntry
from app.schemas.diary import DiaryEntryCreate
from app.services.tmdb_client import tmdb_client


def parse_tmdb_date(value: Optional[str]) -> Optional[date]:
    if not isinstance(value, str) or not value.strip():
        return None
    value = value.strip()
    if len(value) == 4:
        value += "-01-01"
    elif len(value) == 7:
        value += "-01"
    try:
        return date.fromisoformat(value)
    except ValueError:
        return None


class DiaryService:
    """Сервис кэширования медиаданных и управления дневником просмотров."""

    async def get_or_create_media(self, db: AsyncSession, tmdb_id: int, media_type: str) -> Media:
        """Возвращает медиа-объект из локального кэша или сохраняет его из TMDB."""
        # 1. Проверяем наличие в локальной БД
        type_str = "Фильм" if media_type == "movie" else "Сериал"
        type_stmt = select(MediaType).where(MediaType.type_name == type_str)
        media_type_row = (await db.execute(type_stmt)).scalar_one_or_none()
        if not media_type_row:
            raise HTTPException(status_code=500, detail=f"Тип медиа '{type_str}' не найден в справочнике")

        stmt = select(Media).where(
            Media.tmdb_id == tmdb_id,
            Media.media_type_id == media_type_row.media_type_id
        )
        existing_media = (await db.execute(stmt)).scalar_one_or_none()
        if existing_media:
            return existing_media

        # 2. Если нет в локальной базе — подтягиваем полные метаданные из TMDB
        if media_type == "movie":
            details = await tmdb_client.get_movie_details(tmdb_id)
            title = details.get("title") or "Без названия"
            orig_title = details.get("original_title")
            rel_date_str = details.get("release_date")
            duration = details.get("runtime")
        else:
            details = await tmdb_client.get_tv_details(tmdb_id)
            title = details.get("name") or "Без названия"
            orig_title = details.get("original_name")
            rel_date_str = details.get("first_air_date")
            # Для сериала берем среднюю длительность серии или дефолтные 45 минут
            ep_times = details.get("episode_run_time") or []
            duration = ep_times[0] if ep_times else 45

        # 3. Сохраняем в таблицу media
        create_media = insert(Media).values(
            tmdb_id=tmdb_id,
            media_type_id=media_type_row.media_type_id,
            title=title,
            original_title=orig_title,
            release_date=parse_tmdb_date(rel_date_str),
            duration_minutes=duration if duration and duration > 0 else None,
            overview=details.get("overview"),
            poster_path=details.get("poster_path")
        ).on_conflict_do_nothing(constraint="uq_media_tmdb_type").returning(Media)
        new_media = (await db.execute(create_media)).scalar_one_or_none()
        if new_media is None:
            return (await db.execute(stmt)).scalar_one()

        # 4. Привязываем жанры через таблицу media_genres
        raw_genres = details.get("genres", [])
        for g_data in raw_genres:
            tmdb_gid = g_data.get("id")
            g_stmt = select(Genre).where(Genre.tmdb_genre_id == tmdb_gid)
            genre_row = (await db.execute(g_stmt)).scalar_one_or_none()
            if genre_row:
                link = MediaGenre(media_id=new_media.media_id, genre_id=genre_row.genre_id)
                db.add(link)

        await db.flush()
        return new_media

    async def add_entry_via_procedure(
        self, db: AsyncSession, user_id: int, entry_data: DiaryEntryCreate
    ) -> int:
        """Добавляет запись дневника через хранимую процедуру `sp_add_diary_entry`."""
        # Кэшируем или находим media
        media = await self.get_or_create_media(db, entry_data.tmdb_id, entry_data.media_type)

        # Вызов хранимой процедуры sp_add_diary_entry
        # CAST для DATE-параметров — явно задаём тип для psycopg v3 (иначе None вызывает AmbiguousParameter)
        call_query = text("""
            CALL sp_add_diary_entry(
                :user_id,
                :media_id,
                :status_id,
                CAST(:start_date AS DATE),
                CAST(:end_date AS DATE),
                :rating,
                :review_text,
                :entry_id
            );
        """)
        params = {
            "user_id": user_id,
            "media_id": media.media_id,
            "status_id": entry_data.status_id,
            "start_date": entry_data.start_date,
            "end_date": entry_data.end_date,
            "rating": entry_data.rating,
            "review_text": entry_data.review_text,
            "entry_id": None
        }

        result = await db.execute(call_query, params)
        return result.scalar_one()

    async def get_user_diary(
        self,
        db: AsyncSession,
        user_id: int,
        status_id: Optional[int] = None
    ) -> List[DiaryEntry]:
        """Возвращает записи дневника пользователя, отсортированные по дате создания и `view_order` (по убыванию).."""
        stmt = (
            select(DiaryEntry)
            .where(DiaryEntry.user_id == user_id)
            .order_by(DiaryEntry.created_at.desc(), DiaryEntry.view_order.desc())
        )
        if status_id:
            stmt = stmt.where(DiaryEntry.status_id == status_id)

        result = await db.execute(stmt)
        return list(result.scalars().all())


diary_service = DiaryService()
