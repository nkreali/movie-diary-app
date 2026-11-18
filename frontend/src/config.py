from pathlib import Path

# Сетевые адреса
API_BASE_URL = "http://127.0.0.1:8000/api/v1"
TMDB_IMAGE_BASE_URL = "https://image.tmdb.org/t/p/w500"

# Пути к ресурсам
BASE_DIR = Path(__file__).resolve().parent
ASSETS_DIR = BASE_DIR / "assets"
CACHE_DIR = BASE_DIR.parent / ".image_cache"

# Создаем локальную директорию кэширования постеров
CACHE_DIR.mkdir(exist_ok=True)