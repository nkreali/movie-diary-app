"""
Pydantic-схемы аутентификации и управления учётной записью.

Содержит DTO для:
  - регистрации (`UserRegister`);
  - логина (`UserLogin`, зарезервирован; фактический логин идёт через
    `OAuth2PasswordRequestForm`);
  - чтения профиля (`UserRead`);
  - подтверждения удаления аккаунта (`UserDelete`);
  - выдачи JWT-токена (`Token`).
"""
from datetime import datetime
from pydantic import BaseModel, EmailStr, Field, ConfigDict


class UserRegister(BaseModel):
    """Данные для регистрации нового пользователя."""
    username: str = Field(..., min_length=3, max_length=50)
    email: EmailStr
    password: str = Field(..., min_length=6, max_length=128)


class UserLogin(BaseModel):
    """Данные для логина по логину/email и паролю."""
    username_or_email: str
    password: str


class UserRead(BaseModel):
    """Профиль пользователя для отдачи клиенту (без пароля)."""
    user_id: int
    username: str
    email: EmailStr
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

class UserDelete(BaseModel):
    """Подтверждение удаления учётной записи."""
    password: str = Field(..., description="Текущий пароль для подтверждения удаления аккаунта")

class Token(BaseModel):
    """Ответ эндпоинта логина — JWT-токен доступа."""
    access_token: str
    token_type: str = "bearer"
