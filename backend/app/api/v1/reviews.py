"""
Модуль API для работы с рецензиями и оценками к сеансам просмотра.

Предоставляет эндпоинт для создания или обновления (upsert) рецензии,
привязанной к записи дневника текущего пользователя. Операция доступна
только владельцу сеанса; целостность данных (например, запрет отзыва
для статуса «Запланировано») обеспечивается триггером БД
`trg_validate_review_status`.
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.models.user import User
from app.models.diary import DiaryEntry, Review
from app.schemas.diary import ReviewCreate, ReviewUpdate, ReviewRead
from app.api.deps import get_current_user

# Роутер для работы с рецензиями и оценками.
# Префикс "/reviews" и тег "Reviews & Ratings" используются для группировки
# эндпоинтов в документации OpenAPI.
router = APIRouter(prefix="/reviews", tags=["Reviews & Ratings"])


@router.put("/{entry_id}", response_model=ReviewRead, summary="Создать или обновить рецензию к сеансу")
async def upsert_review(
    entry_id: int,
    review_in: ReviewCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Создаёт новую или обновляет существующую рецензию к сеансу просмотра.

    Эндпоинт реализует upsert-логику по `entry_id`:
      - если у сеанса уже есть рецензия, обновляются только те поля
        (`rating`, `review_text`), которые переданы (не `None`);
      - если рецензии нет, создаётся новая запись `Review`, привязанная к сеансу.

    Args:
        entry_id (int): Идентификатор записи дневника, к которой относится рецензия
            (передаётся в пути).
        review_in (ReviewCreate): Данные рецензии — оценка (`rating`) и/или текст
            (`review_text`). Оба поля необязательны для обновления.
        current_user (User): Текущий аутентифицированный пользователь (из `get_current_user`).
        db (AsyncSession): Асинхронная сессия БД, предоставляемая зависимостью `get_db`.

    Returns:
        ReviewRead: Сохранённая рецензия (созданная или обновлённая).

    Raises:
        HTTPException (404 Not Found): Если запись дневника с `entry_id` не найдена
            или принадлежит другому пользователю.
        HTTPException (400 Bad Request): Если при сохранении рецензии сработал
            триггер БД `trg_validate_review_status` (например, попытка оставить
            отзыв для статуса «Запланировано») или иное ограничение целостности.
            Перед возвратом ошибки выполняется откат транзакции (`db.rollback()`).
        HTTPException (401 Unauthorized): Если пользователь не аутентифицирован
            (выбрасывается зависимостью `get_current_user`).
    """
    # Проверяем, принадлежит ли сеанс данному пользователю
    entry_stmt = select(DiaryEntry).where(DiaryEntry.entry_id == entry_id, DiaryEntry.user_id == current_user.user_id)
    entry = (await db.execute(entry_stmt)).scalar_one_or_none()
    if not entry:
        raise HTTPException(status_code=404, detail="Запись дневника не найдена")

    # Ищем существующий отзыв
    rev_stmt = select(Review).where(Review.entry_id == entry_id)
    review = (await db.execute(rev_stmt)).scalar_one_or_none()

    try:
        if review:
            if review_in.rating is not None:
                review.rating = review_in.rating
            if review_in.review_text is not None:
                review.review_text = review_in.review_text
        else:
            review = Review(
                entry_id=entry_id,
                rating=review_in.rating,
                review_text=review_in.review_text
            )
            db.add(review)

        await db.commit()
        await db.refresh(review)
        return review
    except Exception as e:
        await db.rollback()
        # Триггер trg_validate_review_status возбудит исключение, если статус "Запланировано"
        raise HTTPException(status_code=400, detail=f"Ошибка валидации отзыва: {str(e)}")