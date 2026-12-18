import hashlib
import logging
import httpx
from PyQt6.QtCore import pyqtSignal
from PyQt6.QtGui import QPixmap
from src.config import TMDB_IMAGE_BASE_URL, CACHE_DIR
from src.workers.task_runner import NetworkThread

logger = logging.getLogger(__name__)

class ImageLoaderWorker(NetworkThread):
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

        try:
            if cached_file_path.exists():
                pixmap = QPixmap(str(cached_file_path))
                if not pixmap.isNull():
                    self.image_loaded.emit(self.poster_path, pixmap)
                    return

            with httpx.Client(timeout=8.0) as client:
                res = client.get(f"{TMDB_IMAGE_BASE_URL}{self.poster_path}")
                res.raise_for_status()
            pixmap = QPixmap()
            if not pixmap.loadFromData(res.content):
                logger.warning("Не удалось декодировать постер %s", self.poster_path)
                return
            self.image_loaded.emit(self.poster_path, pixmap)
            CACHE_DIR.mkdir(exist_ok=True)
            cached_file_path.write_bytes(res.content)
        except (httpx.HTTPError, OSError) as exc:
            logger.warning("Ошибка загрузки или кэширования постера %s: %s", self.poster_path, exc)
