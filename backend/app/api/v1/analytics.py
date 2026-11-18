from datetime import date
from typing import Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.models.user import User
from app.schemas.analytics import FullAnalyticsResponse, SummaryStatsRead
from app.services.analytics_service import analytics_service
from app.api.deps import get_current_user

router = APIRouter(prefix="/analytics", tags=["Analytics & Reports"])


@router.get("", response_model=FullAnalyticsResponse, summary="Комплексный аналитический срез пользователя")
async def get_analytics(
    from_date: Optional[date] = Query(None, description="Начало периода (YYYY-MM-DD)"),
    to_date: Optional[date] = Query(None, description="Конец периода (YYYY-MM-DD)"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Возвращает сводку, топ жанров и распределение оценок через хранимые функции БД."""
    return await analytics_service.get_full_analytics(
        db=db,
        user_id=current_user.user_id,
        from_date=from_date,
        to_date=to_date
    )