from datetime import date, datetime
from typing import Optional, TYPE_CHECKING
from sqlalchemy import String, Integer, SmallInteger, Date, DateTime, Text, ForeignKey, func, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base

if TYPE_CHECKING:
    from app.models.diary import DiaryEntry


class MediaType(Base):
    __tablename__ = "media_types"

    media_type_id: Mapped[int] = mapped_column(SmallInteger, primary_key=True, autoincrement=True)
    type_name: Mapped[str] = mapped_column(String(20), unique=True, nullable=False)

    media_items: Mapped[list["Media"]] = relationship("Media", back_populates="media_type")


class Genre(Base):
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