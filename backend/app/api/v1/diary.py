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

router = APIRouter(prefix="/diary", tags=["Diary"])


@router.post("", status_code=status.HTTP_201_CREATED, summary="Добавить сеанс просмотра (вызов процедуры)")
async def create_diary_entry(
    entry_in: DiaryEntryCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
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
    stmt = select(DiaryEntry).where(DiaryEntry.entry_id == entry_id, DiaryEntry.user_id == current_user.user_id)
    entry = (await db.execute(stmt)).scalar_one_or_none()
    if not entry:
        raise HTTPException(status_code=404, detail="Запись дневника не найдена")

    # Если переводим в статус "Запланировано" (1), удаляем существующий отзыв,
    # чтобы не нарушать триггер trg_validate_review_status
    if entry_update.status_id == 1 and entry.review:
        await db.delete(entry.review)
        entry.review = None

    if entry_update.status_id is not None:
        entry.status_id = entry_update.status_id

    # Обновление дат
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