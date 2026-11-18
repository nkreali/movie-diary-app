from datetime import datetime
from pydantic import BaseModel, EmailStr, Field, ConfigDict


class UserRegister(BaseModel):
    username: str = Field(..., min_length=3, max_length=50)
    email: EmailStr
    password: str = Field(..., min_length=6, max_length=128)


class UserLogin(BaseModel):
    username_or_email: str
    password: str


class UserRead(BaseModel):
    user_id: int
    username: str
    email: EmailStr
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

class UserDelete(BaseModel):
    password: str = Field(..., description="Текущий пароль для подтверждения удаления аккаунта")

class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
