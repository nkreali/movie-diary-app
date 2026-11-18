import hashlib
from pathlib import Path
import httpx
from PyQt6.QtCore import QThread, pyqtSignal
from PyQt6.QtGui import QPixmap
from src.config import TMDB_IMAGE_BASE_URL, CACHE_DIR


class ImageLoaderWorker(QThread):
    """Фоновый загрузчик изображений постеров с кэшированием на диск."""
    image_loaded = pyqtSignal(str, QPixmap)

    def __init__(self, poster_path: str):
        super().__init__()
        self.poster_path = poster_path

    def run(self):
        if not self.poster_path:
            return

        # Имя файла в локальном кэше формируем по хэшу пути
        cache_hash = hashlib.md5(self.poster_path.encode("utf-8")).hexdigest()
        cached_file_path = CACHE_DIR / f"{cache_hash}.jpg"

        # 1. Если файл уже есть на диске — читаем сразу из кэша
        if cached_file_path.exists():
            pixmap = QPixmap(str(cached_file_path))
            if not pixmap.isNull():
                self.image_loaded.emit(self.poster_path, pixmap)
                return

        # 2. Если нет — скачиваем из TMDB CDN
        full_url = f"{TMDB_IMAGE_BASE_URL}{self.poster_path}"
        try:
            with httpx.Client(timeout=8.0) as client:
                res = client.get(full_url)
                if res.status_code == 200:
                    cached_file_path.write_bytes(res.content)
                    pixmap = QPixmap()
                    pixmap.loadFromData(res.content)
                    self.image_loaded.emit(self.poster_path, pixmap)
        except Exception:
            pass  # При сетевой ошибке просто останется стандартный плейсхолдер