"""
Модуль API для работы с личным дневником просмотров.

Предоставляет эндпоинты для:
  - добавления сеанса просмотра (через хранимую процедуру БД);
  - получения записей дневника с фильтрацией по статусу;
  - удаления записи дневника;
  - обновления сеанса просмотра (статус, даты, отзыв).

Все операции выполняются в контексте текущего аутентифицированного пользователя:
записи других пользователей недоступны.
"""

from typing import List, Optional
from fastapi import APIRouter, Depends, Query, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.models.user import User
from app.models.diary import DiaryEntry, WatchStatus
from app.schemas.diary import DiaryEntryCreate, DiaryEntryRead, DiaryEntryUpdate
from app.services.diary_service import diary_service
from app.api.deps import get_current_user

# Роутер для работы с личным дневником.
# Префикс "/diary" и тег "Diary" используются для группировки
# эндпоинтов в документации OpenAPI.
router = APIRouter(prefix="/diary", tags=["Diary"])


@router.post("", status_code=status.HTTP_201_CREATED, summary="Добавить сеанс просмотра (вызов процедуры)")
async def create_diary_entry(
    entry_in: DiaryEntryCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Добавляет новую запись в личный дневник пользователя.

    Args:
        entry_in (DiaryEntryCreate): Данные новой записи — медиа, статус, даты и т.д.
        current_user (User): Текущий аутентифицированный пользователь (из `get_current_user`).
        db (AsyncSession): Асинхронная сессия БД, предоставляемая зависимостью `get_db`.

    Returns:
        dict: Словарь с сообщением об успехе и `entry_id` созданной записи.

    Raises:
        HTTPException (400 Bad Request): Если хранимая процедура выбросила ошибку
            (например, нарушение бизнес-правил). Перед возвратом ошибки выполняется
            откат транзакции (`db.rollback()`).
        HTTPException (401 Unauthorized): Если пользователь не аутентифицирован
            (выбрасывается зависимостью `get_current_user`).
    """
    try:
        entry_id = await diary_service.add_entry_via_procedure(db, current_user.user_id, entry_in)
        return {"message": "Запись успешно сохранена", "entry_id": entry_id}
    except Exception as e:
        await db.rollback()
        raise HTTPException(status_code=400, detail=f"Ошибка сохранения сеанса: {str(e)}")


@router.get("", response_model=List[DiaryEntryRead], summary="Получить записи личного дневника")
async def get_my_diary(
    status_id: Optional[int] = Query(None, description="Фильтр по статусу (1-Запланировано, 3-Просмотрено)"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Возвращает список записей дневника текущего пользователя.

    Args:
        status_id (int | None): Необязательный фильтр по идентификатору статуса.
            Например, `1` — «Запланировано», `3` — «Просмотрено». Если не указан,
            возвращаются все записи пользователя.
        current_user (User): Текущий аутентифицированный пользователь (из `get_current_user`).
        db (AsyncSession): Асинхронная сессия БД, предоставляемая зависимостью `get_db`.

    Returns:
        List[DiaryEntryRead]: Список записей дневника в виде DTO. Каждая запись
        содержит связанные объекты `media` и `review`, а также имя статуса.

    Raises:
        HTTPException (401 Unauthorized): Если пользователь не аутентифицирован
            (выбрасывается зависимостью `get_current_user`).
    """
    entries = await diary_service.get_user_diary(db, current_user.user_id, status_id)
    # Формируем ответ со схемами DTO
    response = []
    for e in entries:
        response.append(
            DiaryEntryRead(
                entry_id=e.entry_id,
                user_id=e.user_id,
                media_id=e.media_id,
                status_id=e.status_id,
                status_name=e.status.status_name,
                view_order=e.view_order,
                start_date=e.start_date,
                end_date=e.end_date,
                created_at=e.created_at,
                media=e.media,
                review=e.review
            )
        )
    return response


@router.delete("/{entry_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Удалить запись дневника")
async def delete_diary_entry(
    entry_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Удаляет запись дневника текущего пользователя по её идентификатору.

    Args:
        entry_id (int): Идентификатор удаляемой записи (передаётся в пути).
        current_user (User): Текущий аутентифицированный пользователь (из `get_current_user`).
        db (AsyncSession): Асинхронная сессия БД, предоставляемая зависимостью `get_db`.

    Returns:
        None: Ответ с кодом 204 No Content и пустым телом.

    Raises:
        HTTPException (404 Not Found): Если запись с указанным `entry_id` не найдена
            или принадлежит другому пользователю (доступ к чужим записям запрещён).
        HTTPException (401 Unauthorized): Если пользователь не аутентифицирован
            (выбрасывается зависимостью `get_current_user`).
    """
    stmt = select(DiaryEntry).where(DiaryEntry.entry_id == entry_id, DiaryEntry.user_id == current_user.user_id)
    entry = (await db.execute(stmt)).scalar_one_or_none()
    if not entry:
        raise HTTPException(status_code=404, detail="Запись не найдена")

    await db.delete(entry)
    await db.commit()
    return None

@router.put("/{entry_id}", response_model=DiaryEntryRead, summary="Обновить сеанс просмотра (статус, даты)")
async def update_diary_entry(
    entry_id: int,
    entry_update: DiaryEntryUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Обновляет запись дневника текущего пользователя: статус, даты и связанный отзыв.

    Args:
        entry_id (int): Идентификатор обновляемой записи (передаётся в пути).
        entry_update (DiaryEntryUpdate): Данные для обновления — новый статус,
            даты начала и/или окончания.
        current_user (User): Текущий аутентифицированный пользователь (из `get_current_user`).
        db (AsyncSession): Асинхронная сессия БД, предоставляемая зависимостью `get_db`.

    Returns:
        DiaryEntryRead: Обновлённая запись дневника в виде DTO (с именем статуса,
        связанными `media` и `review`).

    Raises:
        HTTPException (404 Not Found): Если запись с указанным `entry_id` не найдена
            или принадлежит другому пользователю.
        HTTPException (400 Bad Request): Если при сохранении изменений произошла
            ошибка (например, нарушение ограничений БД или триггеров). Перед возвратом
            ошибки выполняется откат транзакции (`db.rollback()`).
        HTTPException (401 Unauthorized): Если пользователь не аутентифицирован
            (выбрасывается зависимостью `get_current_user`).
    """
    stmt = select(DiaryEntry).where(DiaryEntry.entry_id == entry_id, DiaryEntry.user_id == current_user.user_id)
    entry = (await db.execute(stmt)).scalar_one_or_none()
    if not entry:
        raise HTTPException(status_code=404, detail="Запись дневника не найдена")

    # Если переводим в статус "Запланировано" (1), удаляем существующий отзыв,
    # дабы не нарушать триггер trg_validate_review_status
    if entry_update.status_id == 1 and entry.review:
        await db.delete(entry.review)
        entry.review = None

    if entry_update.status_id is not None:
        entry.status_id = entry_update.status_id

    # Логика обновления дат
    if entry_update.status_id == 1:
        entry.start_date = None
        entry.end_date = None
    else:
        if entry_update.start_date is not None:
            entry.start_date = entry_update.start_date
        if entry_update.status_id == 2:
            entry.end_date = None
        elif entry_update.end_date is not None:
            entry.end_date = entry_update.end_date

    try:
        await db.commit()
        await db.refresh(entry)
        return DiaryEntryRead(
            entry_id=entry.entry_id,
            user_id=entry.user_id,
            media_id=entry.media_id,
            status_id=entry.status_id,
            status_name=entry.status.status_name,
            view_order=entry.view_order,
            start_date=entry.start_date,
            end_date=entry.end_date,
            created_at=entry.created_at,
            media=entry.media,
            review=entry.review
        )
    except Exception as e:
        await db.rollback()
        raise HTTPException(status_code=400, detail=f"Ошибка обновления сеанса: {str(e)}")