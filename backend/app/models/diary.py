"""
SQLAlchemy-модели дневника просмотров и рецензий.

Содержит:
  - `WatchStatus` — справочник статусов («Запланировано», «Смотрю», «Просмотрено» и т.п.);
  - `DiaryEntry` — запись дневника: пользователь + медиа + статус + даты;
  - `Review` — рецензия (оценка и/или текст) к записи дневника, один-к-одному.

Целостность бизнес-правил (например, запрет отзыва для статуса «Запланировано»)
обеспечивается триггером БД `trg_validate_review_status`.
"""
from datetime import date, datetime
from typing import Optional, TYPE_CHECKING
from sqlalchemy import String, Integer, SmallInteger, Date, DateTime, Text, ForeignKey, func, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base

if TYPE_CHECKING:
    from app.models.user import User
    from app.models.media import Media


class WatchStatus(Base):
    """
    Справочник статусов просмотра.

    Attributes:
        status_id (int): Первичный ключ. Ожидаемые значения:
            1 — «Запланировано», 2 — «Смотрю», 3 — «Просмотрено».
        status_name (str): Уникальное название статуса (до 30 символов).
        diary_entries: Записи дневника с этим статусом.
    """
    __tablename__ = "watch_statuses"

    status_id: Mapped[int] = mapped_column(SmallInteger, primary_key=True, autoincrement=True)
    status_name: Mapped[str] = mapped_column(String(30), unique=True, nullable=False)

    diary_entries: Mapped[list["DiaryEntry"]] = relationship("DiaryEntry", back_populates="status")


class DiaryEntry(Base):
    """
    Запись дневника просмотра — связка «пользователь ↔ медиа» с метаданными сеанса.

    Attributes:
        entry_id (int): Первичный ключ.
        user_id (int): Внешний ключ на `users.user_id` (каскадное удаление).
        media_id (int): Внешний ключ на `media.media_id` (удаление запрещено,
            пока есть записи).
        status_id (int): Внешний ключ на `watch_statuses.status_id`.
        view_order (int): Порядковый номер просмотра для пары (пользователь, медиа),
            по умолчанию 1. Позволяет фиксировать повторные просмотры.
        start_date (date | None): Дата начала просмотра.
        end_date (date | None): Дата окончания просмотра.
        created_at (datetime): Дата и время создания записи (по умолчанию — `CURRENT_TIMESTAMP`).
        user: Владелец записи.
        media: Медиа-объект (жадно загружается, `lazy="joined"`).
        status: Статус просмотра (жадно загружается, `lazy="joined"`).
        review: Рецензия (один-к-одному, `uselist=False`). Удаляется каскадно
            вместе с записью (`cascade="all, delete-orphan"`); жадно загружается,
            `lazy="joined"`.
    """
    __tablename__ = "diary_entries"

    entry_id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.user_id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    media_id: Mapped[int] = mapped_column(
        ForeignKey("media.media_id", ondelete="RESTRICT"),
        nullable=False,
        index=True
    )
    status_id: Mapped[int] = mapped_column(
        SmallInteger,
        ForeignKey("watch_statuses.status_id", ondelete="RESTRICT"),
        nullable=False
    )
    view_order: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    start_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    end_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.current_timestamp(),
        nullable=False
    )

    __table_args__ = (
        UniqueConstraint("user_id", "media_id", "view_order", name="uq_user_media_view"),
    )

    # Связи
    user: Mapped["User"] = relationship("User", back_populates="diary_entries")
    media: Mapped["Media"] = relationship("Media", back_populates="diary_entries", lazy="joined")
    status: Mapped["WatchStatus"] = relationship("WatchStatus", back_populates="diary_entries", lazy="joined")
    review: Mapped[Optional["Review"]] = relationship(
        "Review",
        back_populates="entry",
        uselist=False,
        cascade="all, delete-orphan",
        lazy="joined"
    )


class Review(Base):
    """
    Рецензия к записи дневника (один-к-одному с `DiaryEntry`).

    Attributes:
        review_id (int): Первичный ключ.
        entry_id (int): Внешний ключ на `diary_entries.entry_id` (уникальный,
            каскадное удаление вместе с записью).
        rating (int | None): Оценка (например, 1–10). Может отсутствовать.
        review_text (str | None): Текст рецензии. Может отсутствовать.
        created_at (datetime): Дата и время создания (по умолчанию — `CURRENT_TIMESTAMP`).
        updated_at (datetime | None): Дата и время последнего обновления.
        entry: Запись дневника, к которой относится рецензия.
    """
    __tablename__ = "reviews"

    review_id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    entry_id: Mapped[int] = mapped_column(
        ForeignKey("diary_entries.entry_id", ondelete="CASCADE"),
        unique=True,
        nullable=False
    )
    rating: Mapped[Optional[int]] = mapped_column(SmallInteger, nullable=True)
    review_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.current_timestamp(),
        nullable=False
    )
    updated_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    # Связь
    entry: Mapped["DiaryEntry"] = relationship("DiaryEntry", back_populates="review")