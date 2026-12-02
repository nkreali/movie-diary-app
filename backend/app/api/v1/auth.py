"""
Модуль API для аутентификации и управления учётной записью.

Предоставляет эндпоинты для:
  - регистрации нового пользователя;
  - авторизации и выдачи JWT-токена;
  - получения данных текущего пользователя;
  - удаления учётной записи со всеми связанными данными.

Пароли хешируются и проверяются через сервисный слой `auth_service`.
"""

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select, or_
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.models.user import User
from app.schemas.auth import UserRegister, UserRead, Token, UserDelete
from app.services.auth_service import auth_service
from app.api.deps import get_current_user

# Роутер для аутентификации.
# Префикс "/auth" и тег "Authentication" используются для группировки
# эндпоинтов в документации OpenAPI.
router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", response_model=UserRead, status_code=status.HTTP_201_CREATED, summary="Регистрация нового пользователя")
async def register(user_in: UserRegister, db: AsyncSession = Depends(get_db)):
    """
    Регистрирует нового пользователя.

    Args:
        user_in (UserRegister): Данные регистрации — логин, email и пароль в открытом виде.
        db (AsyncSession): Асинхронная сессия БД, предоставляемая зависимостью `get_db`.

    Returns:
        UserRead: Данные созданного пользователя (без пароля).

    Raises:
        HTTPException (400 Bad Request): Если логин и/или email уже заняты.
        SQLAlchemyError: При ошибках работы с БД (пробрасывается наверх).
    """
    # 1. Поиск совпадений по логину или email
    stmt = select(User).where(or_(User.username == user_in.username, User.email == user_in.email))
    result = await db.execute(stmt)
    existing_users = result.scalars().all()

    # 2. Если найдены совпадения — формируем точную ошибку 400 Bad Request
    if existing_users:
        taken_fields = []
        for u in existing_users:
            if u.username == user_in.username and "логином" not in taken_fields:
                taken_fields.append("логином")
            if u.email == user_in.email and "email" not in taken_fields:
                taken_fields.append("email")

        detail_msg = f"Пользователь с таким {' и '.join(taken_fields)} уже зарегистрирован"
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=detail_msg
        )

    # 3. Создание новой учетной записи
    hashed_pwd = auth_service.hash_password(user_in.password)
    new_user = User(
        username=user_in.username,
        email=user_in.email,
        password_hash=hashed_pwd
    )
    db.add(new_user)
    await db.commit()
    await db.refresh(new_user)
    return new_user


@router.post("/login", response_model=Token, summary="Авторизация и получение JWT токена")
async def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: AsyncSession = Depends(get_db)
):
    """
    Аутентифицирует пользователя и выдаёт JWT-токен доступа.

    Args:
        form_data (OAuth2PasswordRequestForm): Стандартная форма OAuth2 с полями
            `username` (логин или email) и `password`.
        db (AsyncSession): Асинхронная сессия БД, предоставляемая зависимостью `get_db`.

    Returns:
        Token: Объект с полями `access_token` и `token_type` (значение `"bearer"`).

    Raises:
        HTTPException (401 Unauthorized): Если ни одна запись не подошла по паролю.
            В заголовке ответа устанавливается `WWW-Authenticate: Bearer`.
    """
    stmt = select(User).where(or_(User.username == form_data.username, User.email == form_data.username))
    result = await db.execute(stmt)
    users = result.scalars().all()

    # Ищем пользователя, у которого сошелся пароль
    matched_user = None
    for u in users:
        if auth_service.verify_password(form_data.password, u.password_hash):
            matched_user = u
            break

    if not matched_user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Неверный логин или пароль",
            headers={"WWW-Authenticate": "Bearer"},
        )

    access_token = auth_service.create_access_token(data={"sub": str(matched_user.user_id)})
    return Token(access_token=access_token, token_type="bearer")


@router.get("/me", response_model=UserRead, summary="Данные текущего авторизованного пользователя")
async def get_me(current_user: User = Depends(get_current_user)):
    """
    Возвращает данные текущего аутентифицированного пользователя.

    Args:
        current_user (User): Пользователь, полученный через зависимость
            `get_current_user` на основе JWT-токена из заголовка `Authorization`.

    Returns:
        UserRead: Профиль текущего пользователя (без пароля).

    Raises:
        HTTPException (401 Unauthorized): Если токен отсутствует или недействителен
            (выбрасывается зависимостью `get_current_user`).
    """
    return current_user


@router.delete("/me", status_code=status.HTTP_204_NO_CONTENT, summary="Удаление учетной записи со всеми данными")
async def delete_me(
    payload: UserDelete,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Удаляет учётную запись текущего пользователя вместе со всеми связанными данными.

    Для подтверждения операции требуется повторно ввести пароль в теле запроса.

    Args:
        payload (UserDelete): Тело запроса с полем `password` для подтверждения удаления.
        current_user (User): Текущий аутентифицированный пользователь, полученный через
            зависимость `get_current_user`.
        db (AsyncSession): Асинхронная сессия БД, предоставляемая зависимостью `get_db`.

    Returns:
        None: Ответ с кодом 204 No Content и пустым телом.

    Raises:
        HTTPException (400 Bad Request): Если введённый пароль не совпадает с паролем
            текущего пользователя — операция отменяется.
        HTTPException (401 Unauthorized): Если пользователь не аутентифицирован
            (выбрасывается зависимостью `get_current_user`).
    """
    if not auth_service.verify_password(payload.password, current_user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Неверный пароль. Удаление аккаунта отменено"
        )

    await db.delete(current_user)
    await db.commit()
    return None