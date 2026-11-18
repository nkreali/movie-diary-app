from typing import Optional, Callable
from PyQt6.QtWidgets import (
    QFrame,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QWidget
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QPixmap
from src.workers.image_loader import ImageLoaderWorker


class MediaCard(QFrame):
    """Карточка фильма или сериала для отображения в каталоге и дневнике."""

    def __init__(
        self,
        media_id: int,
        title: str,
        media_type: str,
        release_date: Optional[str] = None,
        poster_path: Optional[str] = None,
        rating_or_status: Optional[str] = None,
        action_button_text: str = "В дневник",
        on_action_click: Optional[Callable[[int], None]] = None,
        parent: Optional[QWidget] = None
    ):
        super().__init__(parent)
        self.setObjectName("MediaCard")
        self.setFixedSize(190, 360)

        self.media_id = media_id
        self.poster_path = poster_path
        self.on_action_click = on_action_click

        self._init_ui(title, media_type, release_date, rating_or_status, action_button_text)
        self._load_poster()

    def _init_ui(
        self,
        title: str,
        media_type: str,
        release_date: Optional[str],
        rating_or_status: Optional[str],
        action_button_text: str
    ):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(6)

        # 1. Постер
        self.poster_label = QLabel()
        self.poster_label.setFixedSize(174, 235)
        self.poster_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.poster_label.setStyleSheet("background-color: #141517; border-radius: 6px;")
        self.poster_label.setText("Загрузка...")
        layout.addWidget(self.poster_label)

        # 2. Название
        title_label = QLabel(title)
        title_label.setStyleSheet("font-weight: bold; font-size: 13px; color: #FFFFFF;")
        title_label.setWordWrap(True)
        title_label.setMaximumHeight(36)
        layout.addWidget(title_label)

        # 3. Метаданные (Тип / Год / Статус)
        year_str = release_date.split("-")[0] if release_date else "—"
        type_str = "Фильм" if media_type in ("movie", "Фильм") else "Сериал"

        meta_layout = QHBoxLayout()
        meta_layout.setContentsMargins(0, 0, 0, 0)

        meta_label = QLabel(f"{type_str} • {year_str}")
        meta_label.setStyleSheet("color: #949BA4; font-size: 11px;")
        meta_layout.addWidget(meta_label)

        if rating_or_status:
            badge_label = QLabel(f"★ {rating_or_status}" if rating_or_status.isdigit() else rating_or_status)
            badge_label.setStyleSheet(
                "background-color: #5865F2; color: #FFFFFF; font-size: 10px; font-weight: bold; "
                "padding: 2px 5px; border-radius: 4px;"
            )
            meta_layout.addStretch()
            meta_layout.addWidget(badge_label)

        layout.addLayout(meta_layout)
        layout.addStretch()

        # 4. Кнопка действия
        self.action_btn = QPushButton(action_button_text)
        self.action_btn.setFixedHeight(30)
        self.action_btn.setStyleSheet("font-size: 12px; padding: 4px;")
        if self.on_action_click:
            self.action_btn.clicked.connect(lambda: self.on_action_click(self.media_id))
        layout.addWidget(self.action_btn)

    def _load_poster(self):
        if not self.poster_path:
            self.poster_label.setText("Нет постера")
            return

        self.worker = ImageLoaderWorker(self.poster_path)
        self.worker.image_loaded.connect(self._on_poster_loaded)
        self.worker.start()

    def _on_poster_loaded(self, path: str, pixmap: QPixmap):
        if path == self.poster_path and not pixmap.isNull():
            scaled = pixmap.scaled(
                self.poster_label.size(),
                Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                Qt.TransformationMode.SmoothTransformation
            )
            self.poster_label.setPixmap(scaled)