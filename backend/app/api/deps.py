"""
Зависимости (dependencies) уровня API.

Модуль содержит переиспользуемые FastAPI-зависимости:
  - `oauth2_scheme` — стандартная схема OAuth2 Password Bearer, которая
    извлекает JWT-токен из заголовка `Authorization: Bearer <token>`;
  - `get_current_user` — зависимость, которая декодирует JWT, находит
    пользователя в БД и возвращает его. Используется во всех защищённых
    эндпоинтах (`/diary`, `/reviews`, `/analytics`, `/auth/me` и т.д.).

При ошибках аутентификации зависимость выбрасывает 401 Unauthorized
с заголовком `WWW-Authenticate: Bearer` согласно RFC 6750.
"""
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.config import settings
from app.database import get_db
from app.models.user import User

# Стандартная схема OAuth2 Password Bearer.
# `tokenUrl` указывает на эндпоинт выдачи токена — используется Swagger UI
# для кнопки «Authorize» и автоматической подстановки заголовка
# `Authorization: Bearer <token>` в защищённые запросы.
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")


async def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: AsyncSession = Depends(get_db)
) -> User:
    """
    Извлечение и валидация авторизованного пользователя из JWT токена.
    
    Args:
        token (str): JWT-токен, полученный из заголовка `Authorization` через зависимость `oauth2_scheme`.
        db (AsyncSession): Асинхронная сессия БД, предоставляемая зависимостью `get_db`.

    Returns:
        User: ORM-объект аутентифицированного пользователя.

    Raises:
        HTTPException (401 Unauthorized): В следующих случаях:
          - токен отсутствует или имеет неверный формат;
          - подпись/срок действия токена недействительны (`JWTError`);
          - в токене отсутствует claim `sub`;
          - claim `sub` не приводится к `int` (`ValueError`);
          - пользователь с указанным `user_id` не найден в БД.
        В заголовке ответа устанавливается `WWW-Authenticate: Bearer`, как требует спецификация OAuth2.
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Не удалось подтвердить учетные данные",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        user_id_str: str = payload.get("sub")
        if user_id_str is None:
            raise credentials_exception
        user_id = int(user_id_str)
    except (JWTError, ValueError):
        raise credentials_exception

    stmt = select(User).where(User.user_id == user_id)
    result = await db.execute(stmt)
    user = result.scalar_one_or_none()

    if user is None:
        raise credentials_exception
    return user