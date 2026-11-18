from typing import Any, Dict, List, Optional
from src.api.client import api_client


# --- Авторизация ---
def register_user(username: str, email: str, password: str) -> Dict[str, Any]:
    return api_client.post("/auth/register", json={"username": username, "email": email, "password": password})


def login_user(username: str, password: str) -> str:
    # OAuth2PasswordRequestForm ожидает form-data
    data = {"username": username, "password": password}
    response = api_client.post("/auth/login", data=data)
    token = response["access_token"]
    api_client.set_token(token)
    return token


def get_current_user_profile() -> Dict[str, Any]:
    return api_client.get("/auth/me")


# --- TMDB контент ---
def search_tmdb_media(query: str, page: int = 1) -> List[Dict[str, Any]]:
    return api_client.get("/tmdb/search", params={"query": query, "page": page})


def get_trending_tmdb_media() -> List[Dict[str, Any]]:
    return api_client.get("/tmdb/trending")


# --- Дневник просмотров ---
def get_user_diary(status_id: Optional[int] = None) -> List[Dict[str, Any]]:
    params = {"status_id": status_id} if status_id else None
    return api_client.get("/diary", params=params)


def create_diary_entry(entry_payload: Dict[str, Any]) -> Dict[str, Any]:
    return api_client.post("/diary", json=entry_payload)

def update_diary_entry(entry_id: int, status_id: int, start_date: Optional[str], end_date: Optional[str]) -> Dict[str, Any]:
    return api_client.put(
        f"/diary/{entry_id}",
        json={"status_id": status_id, "start_date": start_date, "end_date": end_date}
    )

def delete_diary_entry(entry_id: int) -> None:
    api_client.delete(f"/diary/{entry_id}")


# --- Рецензии ---
def save_review(entry_id: int, rating: Optional[int], review_text: Optional[str]) -> Dict[str, Any]:
    return api_client.put(f"/reviews/{entry_id}", json={"rating": rating, "review_text": review_text})


# --- Аналитика ---
def get_analytics(from_date: Optional[str] = None, to_date: Optional[str] = None) -> Dict[str, Any]:
    params = {}
    if from_date:
        params["from_date"] = from_date
    if to_date:
        params["to_date"] = to_date
    return api_client.get("/analytics", params=params)

# --- Удаление аккаунта ---
def delete_current_user_account(password: str) -> None:
    """Удаление аккаунта с подтверждением по паролю и сбросом токена."""
    # Используем request напрямую для передачи body в DELETE-запрос
    response = api_client.client.request(
        "DELETE",
        "/auth/me",
        json={"password": password}
    )
    response.raise_for_status()
    api_client.clear_token()