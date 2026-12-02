"""
SQLAlchemy-модель пользователя.

Таблица `users` хранит учётные записи. Пароль хранится только в виде хеша
(`password_hash`). Связанные записи дневника удаляются каскадно при удалении
пользователя.
"""

from datetime import datetime
from typing import TYPE_CHECKING
from sqlalchemy import String, DateTime, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base

if TYPE_CHECKING:
    from app.models.diary import DiaryEntry


class User(Base):
    """
    Учётная запись пользователя.

    Attributes:
        user_id (int): Первичный ключ.
        username (str): Уникальный логин (индексирован).
        email (str): Уникальный email (индексирован).
        password_hash (str): Хеш пароля (алгоритм — на стороне `auth_service`).
        created_at (datetime): Дата и время создания записи (по умолчанию — `CURRENT_TIMESTAMP`).
        diary_entries: Все записи дневника пользователя.
    """
    __tablename__ = "users"

    user_id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    username: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.current_timestamp(),
        nullable=False
    )

    # Связи
    diary_entries: Mapped[list["DiaryEntry"]] = relationship(
        "DiaryEntry",
        back_populates="user",
        cascade="all, delete-orphan"
    )