"""
SQLAlchemy-модели медиа-контента.

Содержит справочники и основную сущность:
  - `MediaType` — тип медиа (фильм, сериал и т.п.);
  - `Genre` — жанр (с привязкой к TMDB через `tmdb_genre_id`);
  - `MediaGenre` — ассоциативная таблица «многие-ко-многим» между медиа и жанрами;
  - `Media` — основная сущность медиа-объекта с метаданными TMDB.

Уникальность `(tmdb_id, media_type_id)` гарантирует, что один и тот же объект
TMDB не будет задублирован в разных типах.
"""

from datetime import date, datetime
from typing import Optional, TYPE_CHECKING
from sqlalchemy import String, Integer, SmallInteger, Date, DateTime, Text, ForeignKey, func, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base

if TYPE_CHECKING:
    from app.models.diary import DiaryEntry


class MediaType(Base):
    """
    Справочник типов медиа (например, «movie», «tv»).

    Attributes:
        media_type_id (int): Первичный ключ.
        type_name (str): Уникальное название типа (до 20 символов).
        media_items: Список медиа-объектов данного типа.
    """
    __tablename__ = "media_types"

    media_type_id: Mapped[int] = mapped_column(SmallInteger, primary_key=True, autoincrement=True)
    type_name: Mapped[str] = mapped_column(String(20), unique=True, nullable=False)

    media_items: Mapped[list["Media"]] = relationship("Media", back_populates="media_type")


class Genre(Base):
    """
    Справочник жанров.

    Attributes:
        genre_id (int): Первичный ключ.
        tmdb_genre_id (int): Идентификатор жанра в TMDB (уникальный).
        genre_name (str): Название жанра (уникальное, до 50 символов).
        media_items: Медиа-объекты, относящиеся к жанру (многие-ко-многим через таблицу `media_genres`).
    """
    __tablename__ = "genres"

    genre_id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    tmdb_genre_id: Mapped[int] = mapped_column(Integer, unique=True, nullable=False)
    genre_name: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)

    media_items: Mapped[list["Media"]] = relationship(
        "Media",
        secondary="media_genres",
        back_populates="genres"
    )


class MediaGenre(Base):
    """
    Ассоциативная таблица связи «медиа ↔ жанр» (многие-ко-многим).

    Поля:
        media_id (int): Внешний ключ на `media.media_id` (каскадное удаление).
        genre_id (int): Внешний ключ на `genres.genre_id` (удаление запрещено, пока есть связанные записи).
    """
    __tablename__ = "media_genres"

    media_id: Mapped[int] = mapped_column(
        ForeignKey("media.media_id", ondelete="CASCADE"),
        primary_key=True
    )
    genre_id: Mapped[int] = mapped_column(
        ForeignKey("genres.genre_id", ondelete="RESTRICT"),
        primary_key=True
    )


class Media(Base):
    """
    Медиа-объект (фильм, сериал и т.п.) с метаданными из TMDB.

    Attributes:
        media_id (int): Первичный ключ.
        tmdb_id (int): Идентификатор в TMDB (в паре с `media_type_id` — уникален).
        media_type_id (int): Внешний ключ на `media_types.media_type_id`.
        title (str): Название (до 255 символов).
        original_title (str | None): Оригинальное название.
        release_date (date | None): Дата выхода.
        duration_minutes (int | None): Длительность в минутах.
        overview (str | None): Описание/синопсис.
        poster_path (str | None): Путь к постеру в TMDB.
        created_at (datetime): Дата и время добавления (по умолчанию — `CURRENT_TIMESTAMP`).
        media_type: Тип медиа.
        genres: Жанры (многие-ко-многим, стратегия загрузки `selectin`
            для предотвращения N+1 при выборке списков).
        diary_entries: Записи дневника, ссылающиеся на этот медиа-объект.
    """
    __tablename__ = "media"

    media_id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    tmdb_id: Mapped[int] = mapped_column(Integer, nullable=False)
    media_type_id: Mapped[int] = mapped_column(
        SmallInteger,
        ForeignKey("media_types.media_type_id", ondelete="RESTRICT"),
        nullable=False
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    original_title: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    release_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    duration_minutes: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    overview: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    poster_path: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.current_timestamp(),
        nullable=False
    )

    __table_args__ = (
        UniqueConstraint("tmdb_id", "media_type_id", name="uq_media_tmdb_type"),
    )

    # Связи
    media_type: Mapped["MediaType"] = relationship("MediaType", back_populates="media_items")
    genres: Mapped[list["Genre"]] = relationship(
        "Genre",
        secondary="media_genres",
        back_populates="media_items",
        lazy="selectin"
    )
    diary_entries: Mapped[list["DiaryEntry"]] = relationship("DiaryEntry", back_populates="media")