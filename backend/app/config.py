"""
Конфигурация приложения на основе `pydantic-settings`.

Все значения по умолчанию в `Settings` — заглушки для локальной разработки
и могут быть переопределены через переменные окружения или файл `.env`
(расположен в корне проекта: `ROOT_DIR / ".env"`). 
В продакшене реальные значения (`SECRET_KEY`, `TMDB_API_KEY`, пароли БД и т.п.) 
задаются только через `.env` или переменные окружения и не храниться в коде.

Экспортируется синглтон `settings`, используемый во всех модулях
(`database`, `config`, `auth_service`, `tmdb_client`, `deps` и др.).
"""
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

# Корень проекта
ROOT_DIR = Path(__file__).resolve().parent.parent.parent


class Settings(BaseSettings):
    POSTGRES_USER: str = "diary_admin"
    POSTGRES_PASSWORD: str = "diary_secret_password"
    POSTGRES_DB: str = "movie_diary"
    POSTGRES_HOST: str = "127.0.0.1"
    POSTGRES_PORT: int = 5432

    TMDB_API_KEY: str = ""

    SECRET_KEY: str = "secret-key-for-local-dev-only"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440

    @property
    def database_url(self) -> str:
        # Используем современный асинхронный драйвер psycopg 3
        return (
            f"postgresql+psycopg://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}@"
            f"{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
        )

    model_config = SettingsConfigDict(
        env_file=ROOT_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )


settings = Settings()