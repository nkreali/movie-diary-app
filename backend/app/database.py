"""
Подключение к базе данных (PostgreSQL, async SQLAlchemy 2.x).

Модуль инициализирует:
  - асинхронный движок `engine` (драйвер `psycopg` v3, DSN из `settings.database_url`);
  - фабрику сессий `AsyncSessionLocal` (`async_sessionmaker`);
  - базовый класс моделей `Base` (`DeclarativeBase`);
  - FastAPI-зависимость `get_db` для выдачи сессии на время запроса.

Все ORM-модели (`User`, `Media`, `DiaryEntry`, `Review` и др.) наследуются
от `Base`; все сервисы и эндпоинты получают сессию через `Depends(get_db)`.
"""
from typing import AsyncGenerator
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine
)
from sqlalchemy.orm import DeclarativeBase
from app.config import settings

# Создание асинхронного движка SQLAlchemy
engine = create_async_engine(
    settings.database_url,
    echo=False,  # можно переключить на True, если нужно увидеть все сгенерированные SQL-запросы в консоли
    pool_size=10,
    max_overflow=20,
    pool_pre_ping=True,      # проверка соединения перед выдачей из пула — предотвращает 500 при разрыве
    pool_recycle=1800,       # пересоздание соединений через 30 мин бездействия
)

# Фабрика асинхронных сессий
AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
)


class Base(DeclarativeBase):
    """Базовый класс для всех ORM-моделей системы."""
    pass


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Генератор сессий базы данных для FastAPI Depends."""
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()