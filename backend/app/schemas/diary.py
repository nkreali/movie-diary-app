"""
Pydantic-схемы дневника просмотров и рецензий.

Содержит DTO для:
  - создания/обновления/чтения рецензии (`ReviewCreate/Update/Read`);
  - создания записи дневника через хранимую процедуру (`DiaryEntryCreate`);
  - частичного обновления записи (`DiaryEntryUpdate`);
  - чтения записи с вложенными медиа и рецензией (`DiaryEntryRead`).
"""
from datetime import date, datetime
from typing import Literal, Optional
from pydantic import BaseModel, Field, ConfigDict
from app.schemas.media import MediaRead


class ReviewBase(BaseModel):
    """Базовые поля рецензии."""
    rating: Optional[int] = Field(None, ge=1, le=10)
    review_text: Optional[str] = None


class ReviewCreate(ReviewBase):
    """Схема создания рецензии.
    Наследует поля `rating` и `review_text` из `ReviewBase`.
        Используется в `PUT /reviews/{entry_id}` (upsert)."""
    pass


class ReviewUpdate(ReviewBase):
    """Схема обновления рецензии.
    Наследует поля `rating` и `review_text` из `ReviewBase`.
    Семантика частичного обновления: поля со значением `None` не изменяются 
        (см. логику `reviews.upsert_review`).
    """
    pass


class ReviewRead(ReviewBase):
    """Рецензия для отдачи клиенту."""
    review_id: int
    entry_id: int
    created_at: datetime
    updated_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


class DiaryEntryCreate(BaseModel):
    """Схема создания сеанса через вызов хранимой процедуры или сервиса."""
    tmdb_id: int
    media_type: Literal["movie", "tv"]
    status_id: int = Field(ge=1, le=32767)
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    rating: Optional[int] = Field(None, ge=1, le=10)
    review_text: Optional[str] = None


class DiaryEntryUpdate(BaseModel):
    """Схема частичного обновления записи дневника."""
    status_id: Optional[int] = Field(None, ge=1, le=32767)
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    review: Optional[ReviewCreate] = Field(
        None, description="Заменить отзыв; null удаляет отзыв, отсутствие поля сохраняет его."
    )


class DiaryEntryRead(BaseModel):
    """Запись дневника для отдачи клиенту."""
    entry_id: int
    user_id: int
    media_id: int
    status_id: int
    status_name: str
    view_order: int
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    created_at: datetime
    media: MediaRead
    review: Optional[ReviewRead] = None

    model_config = ConfigDict(from_attributes=True)
