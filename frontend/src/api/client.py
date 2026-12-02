"""
HTTP-клиент для связи с FastAPI-бэкендом.

Реализован как синглтон: единый экземпляр `httpx.Client` с общим base_url
и заголовком `Authorization` переиспользуется всеми вызовами в приложении.
Хранит текущий JWT-токен и умеет его устанавливать/сбрасывать.

Экспортируется готовый экземпляр `api_client`.
"""
from typing import Any, Dict, Optional
import httpx
from src.config import API_BASE_URL


class APIClient:
    """Синглтон HTTP-клиента для связи с FastAPI бэкендом."""

    _instance: Optional["APIClient"] = None
    token: Optional[str] = None
    client: httpx.Client

    def __new__(cls):
        """Создаёт единственный экземпляр клиента с общим `httpx.Client`."""
        if cls._instance is None:
            cls._instance = super(APIClient, cls).__new__(cls)
            cls._instance.token = None
            cls._instance.client = httpx.Client(base_url=API_BASE_URL, timeout=10.0)
        return cls._instance

    def set_token(self, token: str) -> None:
        """Сохраняет JWT и добавляет его в заголовок `Authorization` всех запросов."""
        self.token = token
        self.client.headers.update({"Authorization": f"Bearer {token}"})

    def clear_token(self) -> None:
        """Сбрасывает JWT и удаляет заголовок `Authorization` из клиента."""
        self.token = None
        if "Authorization" in self.client.headers:
            del self.client.headers["Authorization"]

    def is_authenticated(self) -> bool:
        """Возвращает `True`, если в клиенте установлен токен."""
        return self.token is not None

    def _handle_response(self, response: httpx.Response) -> Any:
        """Обработка ответа с извлечением внятного сообщения об ошибке из JSON."""
        try:
            response.raise_for_status()
            if response.status_code == 204:
                return None
            return response.json()
        except httpx.HTTPStatusError as e:
            # Извлекаем поле 'detail' из ответа FastAPI
            error_message = None
            try:
                err_data = response.json()
                if isinstance(err_data, dict):
                    error_message = err_data.get("detail")
            except Exception:
                pass

            if error_message:
                raise RuntimeError(error_message) from e
            raise RuntimeError(f"Ошибка сервера ({response.status_code}): {response.text}") from e
        except httpx.RequestError as e:
            raise RuntimeError(f"Ошибка сети: не удалось связаться с сервером ({str(e)})") from e

    def get(self, endpoint: str, params: Optional[Dict[str, Any]] = None) -> Any:
        """Выполняет GET-запрос и возвращает разобранный ответ."""
        response = self.client.get(endpoint, params=params)
        return self._handle_response(response)

    def post(self, endpoint: str, json: Optional[Dict[str, Any]] = None, data: Optional[Dict[str, Any]] = None) -> Any:
        """Выполняет POST-запрос (JSON и/или form-data) и возвращает разобранный ответ."""
        response = self.client.post(endpoint, json=json, data=data)
        return self._handle_response(response)

    def put(self, endpoint: str, json: Optional[Dict[str, Any]] = None) -> Any:
        """Выполняет PUT-запрос с JSON-телом и возвращает разобранный ответ."""
        response = self.client.put(endpoint, json=json)
        return self._handle_response(response)

    def delete(self, endpoint: str) -> None:
        """Выполняет DELETE-запрос; тело ответа игнорируется (ожидается 204)."""
        response = self.client.delete(endpoint)
        self._handle_response(response)


api_client = APIClient()