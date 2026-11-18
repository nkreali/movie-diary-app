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
    echo=False,  # Включите True, если захотите видеть все сгенерированные SQL-запросы в консоли
    pool_size=10,
    max_overflow=20,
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