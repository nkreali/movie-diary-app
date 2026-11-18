from datetime import date, datetime
from typing import Optional
from pydantic import BaseModel, Field, ConfigDict
from app.schemas.media import MediaRead


class ReviewBase(BaseModel):
    rating: Optional[int] = Field(None, ge=1, le=10)
    review_text: Optional[str] = None


class ReviewCreate(ReviewBase):
    pass


class ReviewUpdate(ReviewBase):
    pass


class ReviewRead(ReviewBase):
    review_id: int
    entry_id: int
    created_at: datetime
    updated_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


class DiaryEntryCreate(BaseModel):
    """Схема создания сеанса через вызов хранимой процедуры или сервиса."""
    tmdb_id: int
    media_type: str  # "movie" или "tv"
    status_id: int
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    rating: Optional[int] = Field(None, ge=1, le=10)
    review_text: Optional[str] = None


class DiaryEntryUpdate(BaseModel):
    status_id: Optional[int] = None
    start_date: Optional[date] = None
    end_date: Optional[date] = None


class DiaryEntryRead(BaseModel):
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