"""
Модуль API для аналитики и отчётов.

Предоставляет эндпоинты для получения комплексной аналитики по пользователю:
сводной статистики, топ жанров и распределения оценок. Данные рассчитываются
с помощью хранимых функций БД через сервисный слой.
"""

from datetime import date
from typing import Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.models.user import User
from app.schemas.analytics import FullAnalyticsResponse, SummaryStatsRead
from app.services.analytics_service import analytics_service
from app.api.deps import get_current_user

# Роутер для аналитики и отчётов.
# Префикс "/analytics" и тег "Analytics & Reports" используются для группировки
# эндпоинтов в документации OpenAPI.
router = APIRouter(prefix="/analytics", tags=["Analytics & Reports"])


@router.get(
        "", 
        response_model=FullAnalyticsResponse, 
        summary="Комплексный аналитический срез пользователя")
async def get_analytics(
    from_date: Optional[date] = Query(None, description="Начало периода (YYYY-MM-DD)"),
    to_date: Optional[date] = Query(None, description="Конец периода (YYYY-MM-DD)"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Возвращает комплексный аналитический срез для текущего аутентифицированного пользователя.

    Эндпоинт агрегирует данные из хранимых функций БД и формирует ответ, содержащий:
      - сводную статистику (`SummaryStatsRead`);
      - топ жанров;
      - распределение оценок.

    Args:
        from_date (date | None): Начало периода в формате YYYY-MM-DD.
            Если не указано, период не ограничивается снизу.
        to_date (date | None): Конец периода в формате YYYY-MM-DD.
            Если не указано, период не ограничивается сверху.
        current_user (User): Текущий пользователь, полученный через зависимость
            `get_current_user`. Идентификатор пользователя используется для
            фильтрации данных.
        db (AsyncSession): Асинхронная сессия БД, предоставляемая зависимостью
            `get_db`.

    Returns:
        FullAnalyticsResponse: Объект с полной аналитикой по пользователю
        за указанный период (или за всё время, если период не задан).

    Raises:
        HTTPException: Может быть выброшено зависимостью `get_current_user`,
            если пользователь не аутентифицирован или токен недействителен.
        SQLAlchemyError: Может возникнуть при ошибках выполнения запросов
            к базе данных (пробрасывается наверх для обработки в middleware).
    """
    return await analytics_service.get_full_analytics(
        db=db,
        user_id=current_user.user_id,
        from_date=from_date,
        to_date=to_date
    )