from typing import List, Dict, Any
from PyQt6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QGridLayout,
    QLabel
)
from PyQt6.QtCore import Qt
from src.api.endpoints import get_trending_tmdb_media, search_tmdb_media
from src.components.media_card import MediaCard
from src.views.entry_dialog import EntryDialog
from src.workers.task_runner import ApiWorker


class CatalogView(QWidget):
    """Экран каталога с поиском по TMDB и витриной популярных картин."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._current_items: List[Dict[str, Any]] = []
        self.worker = None
        self._pending_query = None
        self._init_ui()
        self.load_trending()

    def _init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(24, 20, 24, 20)
        main_layout.setSpacing(16)

        # 1. Верхняя панель управления (Поиск и переключатели)
        top_bar = QHBoxLayout()
        top_bar.setSpacing(10)

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Поиск фильмов и сериалов в TMDB по названию...")
        self.search_input.setFixedHeight(38)
        self.search_input.returnPressed.connect(self._handle_search)

        self.search_btn = QPushButton("Найти")
        self.search_btn.setFixedHeight(38)
        self.search_btn.setFixedWidth(100)
        self.search_btn.clicked.connect(self._handle_search)

        self.trending_btn = QPushButton("🔥 Популярное")
        self.trending_btn.setObjectName("secondaryBtn")
        self.trending_btn.setFixedHeight(38)
        self.trending_btn.setFixedWidth(130)
        self.trending_btn.clicked.connect(self.load_trending)

        top_bar.addWidget(self.search_input)
        top_bar.addWidget(self.search_btn)
        top_bar.addWidget(self.trending_btn)
        main_layout.addLayout(top_bar)

        # Индикатор статуса / результатов
        self.status_label = QLabel("Загрузка подборки...")
        self.status_label.setStyleSheet("color: #949BA4; font-size: 13px;")
        main_layout.addWidget(self.status_label)

        # 2. Прокручиваемая область с адаптивной сеткой карточек
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setStyleSheet("QScrollArea { border: none; background: transparent; }")

        self.grid_container = QWidget()
        self.grid_container.setStyleSheet("background: transparent;")
        self.grid_layout = QGridLayout(self.grid_container)
        self.grid_layout.setSpacing(16)
        self.grid_layout.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)

        self.scroll_area.setWidget(self.grid_container)
        main_layout.addWidget(self.scroll_area)

    def load_trending(self):
        """Загрузка популярных картин недели."""
        self.search_input.clear()
        self.status_label.setText("Загрузка популярных фильмов и сериалов недели...")
        self._clear_grid()

        self._load_query("")

    def _handle_search(self):
        query = self.search_input.text().strip()
        if not query:
            self.load_trending()
            return

        self.status_label.setText(f"Поиск по запросу «{query}»...")
        self._clear_grid()

        self._load_query(query)

    def _load_query(self, query: str):
        if self.worker is not None:
            if self._pending_query is None:
                self.worker.succeeded.disconnect(self._render_results)
                self.worker.error.disconnect(self._on_error)
            self._pending_query = query
            return

        self.worker = ApiWorker(search_tmdb_media, query) if query else ApiWorker(get_trending_tmdb_media)
        self.worker.succeeded.connect(self._render_results)
        self.worker.error.connect(self._on_error)
        self.worker.finished.connect(self._search_finished)
        self.worker.start()

    def _search_finished(self):
        self.worker = None
        if self._pending_query is not None:
            query = self._pending_query
            self._pending_query = None
            self._load_query(query)

    def _render_results(self, items: List[Dict[str, Any]]):
        if self.sender() is not self.worker or self._pending_query is not None:
            return  # Сигнал мог попасть в очередь GUI до disconnect().
        self._clear_grid()
        self._current_items = items

        if not items:
            self.status_label.setText("Ничего не найдено. Попробуйте изменить формулировку запроса.")
            return

        self.status_label.setText(f"Найдено наименований: {len(items)}")

        # Располагаем карточки по 4 в строку
        columns = 4
        for idx, item in enumerate(items):
            row = idx // columns
            col = idx % columns

            card = MediaCard(
                media_id=item["tmdb_id"],
                title=item["title"],
                media_type=item.get("media_type", "movie"),
                release_date=item.get("release_date"),
                poster_path=item.get("poster_path"),
                rating_or_status=f"{item['vote_average']:.1f}" if item.get("vote_average") else None,
                action_button_text="+ В дневник",
                on_action_click=self._open_entry_dialog
            )
            self.grid_layout.addWidget(card, row, col)

    def _open_entry_dialog(self, tmdb_id: int):
        # Находим данные кликнутого элемента
        media_item = next((item for item in self._current_items if item["tmdb_id"] == tmdb_id), None)
        if not media_item:
            return

        dialog = EntryDialog(media_item, parent=self)
        dialog.exec()

    def _clear_grid(self):
        while self.grid_layout.count():
            item = self.grid_layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()

    def _on_error(self, err_msg: str):
        if self.sender() is self.worker and self._pending_query is None:
            self.status_label.setText(f"Ошибка загрузки данных: {err_msg}")
