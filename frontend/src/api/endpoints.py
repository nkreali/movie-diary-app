"""
Высокоуровневые функции-обёртки над `api_client`.

Каждая функция соответствует одному эндпоинту бэкенда и возвращает
разобранный ответ (dict/list) либо `None`. Ошибки приходят в виде
`RuntimeError` с текстом из поля `detail` (см. `APIClient._handle_response`).
"""
from typing import Any, Dict, List, Optional
from src.api.client import api_client


# Авторизация
def register_user(username: str, email: str, password: str) -> Dict[str, Any]:
    """Регистрирует пользователя и возвращает его профиль."""
    return api_client.post("/auth/register", json={"username": username, "email": email, "password": password})


def login_user(username: str, password: str) -> str:
    """Авторизовывает пользователя, сохраняет JWT в клиенте и возвращает токен."""
    # OAuth2PasswordRequestForm ожидает form-data
    data = {"username": username, "password": password}
    response = api_client.post("/auth/login", data=data)
    token = response["access_token"]
    api_client.set_token(token)
    return token


def get_current_user_profile() -> Dict[str, Any]:
    """Возвращает профиль текущего авторизованного пользователя."""
    return api_client.get("/auth/me")


# TMDB
def search_tmdb_media(query: str, page: int = 1) -> List[Dict[str, Any]]:
    """Ищет фильмы и сериалы в TMDB по строке запроса."""
    return api_client.get("/tmdb/search", params={"query": query, "page": page})


def get_trending_tmdb_media() -> List[Dict[str, Any]]:
    """Возвращает список популярных фильмов и сериалов за неделю."""
    return api_client.get("/tmdb/trending")


# Дневник просмотров
def get_user_diary(status_id: Optional[int] = None) -> List[Dict[str, Any]]:
    """Возвращает записи дневника пользователя (опционально — с фильтром по статусу)."""
    params = {"status_id": status_id} if status_id else None
    return api_client.get("/diary", params=params)


def create_diary_entry(entry_payload: Dict[str, Any]) -> Dict[str, Any]:
    """Создаёт новую запись дневника через хранимую процедуру бэкенда."""
    return api_client.post("/diary", json=entry_payload)

def update_diary_entry(
    entry_id: int, status_id: int, start_date: Optional[str], end_date: Optional[str],
    review: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Обновляет сеанс и, если передан, заменяет отзыв в той же транзакции."""
    payload = {"status_id": status_id, "start_date": start_date, "end_date": end_date}
    if review is not None:
        payload["review"] = review
    return api_client.put(f"/diary/{entry_id}", json=payload)

def delete_diary_entry(entry_id: int) -> None:
    """Удаляет запись дневника по её идентификатору."""
    api_client.delete(f"/diary/{entry_id}")


# Рецензии
def save_review(entry_id: int, rating: Optional[int], review_text: Optional[str]) -> Dict[str, Any]:
    """Создаёт или обновляет рецензию (оценку/текст) к записи дневника."""
    return api_client.put(f"/reviews/{entry_id}", json={"rating": rating, "review_text": review_text})


# Аналитика
def get_analytics(from_date: Optional[str] = None, to_date: Optional[str] = None) -> Dict[str, Any]:
    """Возвращает аналитический срез пользователя за указанный период (или за всё время)."""
    params = {}
    if from_date:
        params["from_date"] = from_date
    if to_date:
        params["to_date"] = to_date
    return api_client.get("/analytics", params=params)

# Удаление аккаунта
def delete_current_user_account(password: str) -> None:
    """Удаляет аккаунт с подтверждением по паролю и сбрасывает токен клиента."""
    # Используем request напрямую для передачи body в DELETE-запрос
    response = api_client.client.request(
        "DELETE",
        "/auth/me",
        json={"password": password}
    )
    response.raise_for_status()
    api_client.clear_token()
