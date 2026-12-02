"""
Сервис аутентификации: хеширование паролей и генерация JWT.

Реализует:
  - хеширование паролей по схеме PBKDF2-HMAC-SHA256 с уникальной солью
    (формат хранения: `<salt>$<hash>`);
  - проверку пароля по сохранённому хешу (constant-time сравнение);
  - создание подписанного JWT-токена доступа с claim `sub` и `exp`.

Экспортируется синглтон `auth_service`.
"""
import hashlib
import os
import secrets
from datetime import datetime, timedelta, timezone
from typing import Optional
from jose import jwt
from app.config import settings


class AuthService:
    """Сервис хэширования паролей и генерации JWT токенов."""

    @staticmethod
    def hash_password(password: str) -> str:
        """Безопасное хэширование пароля с уникальной солью (PBKDF2-HMAC-SHA256)."""
        salt = os.urandom(16).hex()
        pwd_hash = hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), salt.encode("utf-8"), 100_000
        ).hex()
        return f"{salt}${pwd_hash}"

    @staticmethod
    def verify_password(plain_password: str, stored_hash: str) -> bool:
        """Проверка соответствия пароля сохранённому хэшу."""
        try:
            salt, original_hash = stored_hash.split("$", 1)
            candidate_hash = hashlib.pbkdf2_hmac(
                "sha256", plain_password.encode("utf-8"), salt.encode("utf-8"), 100_000
            ).hex()
            return secrets.compare_digest(candidate_hash, original_hash)
        except Exception:
            return False

    @staticmethod
    def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
        """Создание подписанного JWT-токена доступа."""
        to_encode = data.copy()
        if expires_delta:
            expire = datetime.now(timezone.utc) + expires_delta
        else:
            expire = datetime.now(timezone.utc) + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
        
        to_encode.update({"exp": expire})
        encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
        return encoded_jwt


auth_service = AuthService()