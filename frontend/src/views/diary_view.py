from typing import List, Dict, Any, Optional
from PyQt6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QComboBox,
    QScrollArea,
    QFrame,
    QMessageBox,
    QDialog,
    QTextEdit,
)
from PyQt6.QtCore import Qt, QDate
from PyQt6.QtGui import QPixmap
from src.api.endpoints import get_user_diary, delete_diary_entry, update_diary_entry
from src.watch_status import STATUS_LABELS, WatchStatus
from src.workers.task_runner import ApiWorker
from src.workers.image_loader import ImageLoaderWorker
from src.components.clickable_date_edit import ClickableDateEdit


class EditDiaryEntryDialog(QDialog):
    """Диалог изменения параметров записи: статуса, дат, оценки и текста рецензии."""

    def __init__(self, entry: Dict[str, Any], parent=None):
        super().__init__(parent)
        self.entry = entry
        media = entry.get("media", {})
        self.setWindowTitle(f"Редактирование: {media.get('title', 'Сеанс')}")
        self.setFixedSize(460, 560)
        self.setWindowFlags(self.windowFlags() & ~Qt.WindowType.WindowContextHelpButtonHint)

        self._init_ui()
        self._on_status_changed()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(12)

        # 1. Заголовок
        title_label = QLabel(self.entry.get("media", {}).get("title", ""))
        title_label.setStyleSheet("font-size: 16px; font-weight: bold; color: #FFFFFF;")
        layout.addWidget(title_label)

        # 2. Статус
        layout.addWidget(QLabel("Статус просмотра:"))
        self.status_combo = QComboBox()
        self.status_combo.setFixedHeight(34)
        for s_id, s_name in STATUS_LABELS.items():
            self.status_combo.addItem(s_name, s_id.value)

        cur_status = self.entry.get("status_id", WatchStatus.COMPLETED.value)
        idx = self.status_combo.findData(cur_status)
        if idx >= 0:
            self.status_combo.setCurrentIndex(idx)
        self.status_combo.currentIndexChanged.connect(self._on_status_changed)
        layout.addWidget(self.status_combo)

        # 3. Даты
        dates_layout = QHBoxLayout()
        dates_layout.setSpacing(10)

        # Дата начала
        start_vbox = QVBoxLayout()
        start_vbox.addWidget(QLabel("Дата начала:"))
        self.start_date_edit = ClickableDateEdit()
        self.start_date_edit.setFixedHeight(34)
        start_val = self.entry.get("start_date")
        self.start_date_edit.setDate(QDate.fromString(start_val, "yyyy-MM-dd") if start_val else QDate.currentDate())
        start_vbox.addWidget(self.start_date_edit)
        dates_layout.addLayout(start_vbox)

        # Дата окончания
        end_vbox = QVBoxLayout()
        end_vbox.addWidget(QLabel("Дата окончания:"))
        self.end_date_edit = ClickableDateEdit()
        self.end_date_edit.setFixedHeight(34)
        end_val = self.entry.get("end_date")
        self.end_date_edit.setDate(QDate.fromString(end_val, "yyyy-MM-dd") if end_val else QDate.currentDate())
        end_vbox.addWidget(self.end_date_edit)
        dates_layout.addLayout(end_vbox)
        layout.addLayout(dates_layout)

        # 4. Оценка
        rate_layout = QHBoxLayout()
        rate_layout.addWidget(QLabel("Личная оценка:"))
        self.rating_combo = QComboBox()
        self.rating_combo.setFixedHeight(34)
        self.rating_combo.addItem("Без оценки", None)
        for r in range(10, 0, -1):
            self.rating_combo.addItem(f"{r} из 10", r)

        review = self.entry.get("review") or {}
        cur_rating = review.get("rating")
        if cur_rating:
            r_idx = self.rating_combo.findData(cur_rating)
            if r_idx >= 0:
                self.rating_combo.setCurrentIndex(r_idx)
        rate_layout.addWidget(self.rating_combo)
        layout.addLayout(rate_layout)

        # 5. Текст рецензии
        layout.addWidget(QLabel("Рецензия / Заметки:"))
        self.text_input = QTextEdit()
        self.text_input.setPlaceholderText("Ваши впечатления...")
        if review.get("review_text"):
            self.text_input.setPlainText(review.get("review_text"))
        layout.addWidget(self.text_input)

        # 6. Кнопки
        btn_layout = QHBoxLayout()
        cancel_btn = QPushButton("Отмена")
        cancel_btn.setObjectName("secondaryBtn")
        cancel_btn.setFixedHeight(36)
        cancel_btn.clicked.connect(self.reject)

        self.save_btn = QPushButton("Сохранить изменения")
        self.save_btn.setFixedHeight(36)
        self.save_btn.clicked.connect(self._handle_save)

        btn_layout.addWidget(cancel_btn)
        btn_layout.addWidget(self.save_btn)
        layout.addLayout(btn_layout)

    def _on_status_changed(self):
        status_id = self.status_combo.currentData()
        if status_id == WatchStatus.PLANNED:
            self.start_date_edit.setEnabled(False)
            self.end_date_edit.setEnabled(False)
            self.rating_combo.setCurrentIndex(0)
            self.rating_combo.setEnabled(False)
            self.text_input.clear()
            self.text_input.setEnabled(False)
        elif status_id == WatchStatus.IN_PROGRESS:
            self.start_date_edit.setEnabled(True)
            self.end_date_edit.setEnabled(False)
            self.rating_combo.setEnabled(True)
            self.text_input.setEnabled(True)
        else:  # Просмотрено / Брошено
            self.start_date_edit.setEnabled(True)
            self.end_date_edit.setEnabled(True)
            self.rating_combo.setEnabled(True)
            self.text_input.setEnabled(True)

        # Визуальное затемнение отключённых полей дат
        gray_style = "QDateEdit:disabled { color: #5A5A5A; background-color: #1A1A1C; }"
        self.start_date_edit.setStyleSheet(gray_style)
        self.end_date_edit.setStyleSheet(gray_style)

    def _validate_dates(self, status_id: int) -> bool:
        start = self.start_date_edit.date()
        end = self.end_date_edit.date()

        if status_id in (WatchStatus.COMPLETED, WatchStatus.DROPPED) and start > end:
            QMessageBox.warning(self, "Ошибка", "Дата начала не может быть позже даты окончания!")
            return False
        return True

    def _handle_save(self):
        status_id = self.status_combo.currentData()
        if not self._validate_dates(status_id):
            return

        start = self.start_date_edit.date().toString("yyyy-MM-dd") if self.start_date_edit.isEnabled() else None
        end = self.end_date_edit.date().toString("yyyy-MM-dd") if self.end_date_edit.isEnabled() else None
        review = {"rating": self.rating_combo.currentData(), "review_text": self.text_input.toPlainText().strip() or None}
        self.worker = ApiWorker(update_diary_entry, self.entry["entry_id"], status_id, start, end, review)
        self.worker.succeeded.connect(self.accept)
        self.worker.error.connect(self._on_save_error)
        self.setEnabled(False)
        self.save_btn.setText("Сохранение...")
        self.worker.start()

    def reject(self):
        if self.isEnabled():
            super().reject()

    def _on_save_error(self, message: str):
        self.setEnabled(True)
        self.save_btn.setText("Сохранить изменения")
        QMessageBox.critical(self, "Ошибка сохранения", message)


class DiaryItemCard(QFrame):
    """Горизонтальная плашка записи дневника с постером, статусом и рецензией."""

    def __init__(self, entry: Dict[str, Any], on_refresh_needed, parent=None):
        super().__init__(parent)
        self.entry = entry
        self.on_refresh_needed = on_refresh_needed

        self.setObjectName("MediaCard")
        self.setFixedHeight(150)
        self._init_ui()

    def _init_ui(self):
        main_layout = QHBoxLayout(self)
        main_layout.setContentsMargins(10, 10, 14, 10)
        main_layout.setSpacing(14)

        media = self.entry.get("media", {})
        review = self.entry.get("review") or {}

        # 1. Постер
        self.poster_label = QLabel()
        self.poster_label.setFixedSize(88, 130)
        self.poster_label.setStyleSheet("background-color: #141517; border-radius: 6px;")
        self.poster_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.poster_label.setText("Постер")
        main_layout.addWidget(self.poster_label)

        poster_path = media.get("poster_path")
        if poster_path:
            self.worker = ImageLoaderWorker(poster_path)
            self.worker.image_loaded.connect(self._on_poster_loaded)
            self.worker.start()

        # 2. Инфо
        info_layout = QVBoxLayout()
        info_layout.setSpacing(4)

        title = media.get("title", "Без названия")
        rel_date = media.get("release_date")
        year = rel_date.split("-")[0] if rel_date else "—"

        header_layout = QHBoxLayout()
        title_label = QLabel(f"{title} ({year})")
        title_label.setStyleSheet("font-size: 15px; font-weight: bold; color: #FFFFFF;")
        header_layout.addWidget(title_label)

        view_order = self.entry.get("view_order", 1)
        order_badge = QLabel(f"Сеанс #{view_order}" if view_order > 1 else "Просмотр #1")
        order_badge.setStyleSheet("color: #949BA4; font-size: 11px; margin-left: 6px;")
        header_layout.addWidget(order_badge)
        header_layout.addStretch()
        info_layout.addLayout(header_layout)

        # Статус и даты
        meta_layout = QHBoxLayout()
        status_name = self.entry.get("status_name", "")
        status_color = "#5865F2"
        if status_name == "Просмотрено":
            status_color = "#57F287"
        elif status_name == "Запланировано":
            status_color = "#FEE75C"
        elif status_name == "Брошено":
            status_color = "#ED4245"

        status_badge = QLabel(status_name)
        status_badge.setStyleSheet(
            f"background-color: {status_color}; color: #141517; font-size: 11px; font-weight: bold; "
            f"padding: 2px 6px; border-radius: 4px;"
        )
        meta_layout.addWidget(status_badge)

        start_d = self.entry.get("start_date") or "—"
        end_d = self.entry.get("end_date") or "—"
        dates_label = QLabel(f"Даты: {start_d} → {end_d}")
        dates_label.setStyleSheet("color: #949BA4; font-size: 12px; margin-left: 8px;")
        meta_layout.addWidget(dates_label)
        meta_layout.addStretch()
        info_layout.addLayout(meta_layout)

        # Оценка и отзыв
        rating = review.get("rating")
        review_text = review.get("review_text")

        rev_layout = QHBoxLayout()
        if rating:
            rate_label = QLabel(f"★ {rating}/10")
            rate_label.setStyleSheet("color: #FEE75C; font-weight: bold; font-size: 12px;")
            rev_layout.addWidget(rate_label)

        if review_text:
            text_preview = review_text if len(review_text) <= 90 else review_text[:87] + "..."
            snippet = QLabel(f"«{text_preview}»")
            snippet.setStyleSheet("color: #DBDEE1; font-style: italic; font-size: 12px;")
            rev_layout.addWidget(snippet)
        elif not rating:
            rev_layout.addWidget(QLabel("Без отзыва"))

        rev_layout.addStretch()
        info_layout.addLayout(rev_layout)
        info_layout.addStretch()
        main_layout.addLayout(info_layout, stretch=1)

        # 3. Кнопки действий
        actions_layout = QVBoxLayout()
        actions_layout.setSpacing(6)
        actions_layout.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)

        edit_btn = QPushButton("Изменить")
        edit_btn.setObjectName("secondaryBtn")
        edit_btn.setFixedSize(96, 32)
        edit_btn.setStyleSheet("font-size: 12px; padding: 2px;")
        edit_btn.clicked.connect(self._open_edit_dialog)
        actions_layout.addWidget(edit_btn)

        del_btn = QPushButton("Удалить")
        del_btn.setObjectName("dangerBtn")
        del_btn.setFixedSize(96, 32)
        del_btn.setStyleSheet("font-size: 12px; padding: 2px;")
        del_btn.clicked.connect(self._handle_delete)
        actions_layout.addWidget(del_btn)

        main_layout.addLayout(actions_layout)

    def _on_poster_loaded(self, _, pixmap: QPixmap):
        if not pixmap.isNull():
            scaled = pixmap.scaled(
                self.poster_label.size(),
                Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                Qt.TransformationMode.SmoothTransformation
            )
            self.poster_label.setPixmap(scaled)

    def _open_edit_dialog(self):
        dlg = EditDiaryEntryDialog(entry=self.entry, parent=self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            self.on_refresh_needed()

    def _handle_delete(self):
        media_title = self.entry.get("media", {}).get("title", "эту запись")
        reply = QMessageBox.question(
            self,
            "Подтверждение удаления",
            f"Удалить из дневника сеанс просмотра «{media_title}»?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            try:
                delete_diary_entry(self.entry["entry_id"])
                self.on_refresh_needed()
            except Exception as e:
                QMessageBox.critical(self, "Ошибка удаления", f"Не удалось удалить запись:\n{str(e)}")


class DiaryView(QWidget):
    """Экран персонального дневника кинопросмотров."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._init_ui()
        self.refresh_diary()

    def _init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(24, 20, 24, 20)
        main_layout.setSpacing(14)

        # 1. Верхняя панель фильтров
        top_bar = QHBoxLayout()
        top_bar.setSpacing(10)

        title = QLabel("Мой дневник просмотров")
        title.setStyleSheet("font-size: 18px; font-weight: bold; color: #FFFFFF;")
        top_bar.addWidget(title)
        top_bar.addStretch()

        filter_label = QLabel("Статус:")
        top_bar.addWidget(filter_label)

        self.status_filter = QComboBox()
        self.status_filter.setFixedHeight(34)
        self.status_filter.setFixedWidth(160)
        self.status_filter.addItem("Все статусы", None)
        for status_id, label in STATUS_LABELS.items():
            self.status_filter.addItem(label, status_id.value)
        self.status_filter.currentIndexChanged.connect(self.refresh_diary)
        top_bar.addWidget(self.status_filter)

        self.refresh_btn = QPushButton("🔄 Обновить")
        self.refresh_btn.setObjectName("secondaryBtn")
        self.refresh_btn.setFixedHeight(34)
        self.refresh_btn.setMinimumWidth(130)
        self.refresh_btn.clicked.connect(self.refresh_diary)
        top_bar.addWidget(self.refresh_btn)

        main_layout.addLayout(top_bar)

        # Индикатор количества
        self.count_label = QLabel("Загрузка...")
        self.count_label.setStyleSheet("color: #949BA4; font-size: 13px;")
        main_layout.addWidget(self.count_label)

        # 2. Прокручиваемый список записей
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setStyleSheet("QScrollArea { border: none; background: transparent; }")

        self.list_container = QWidget()
        self.list_container.setStyleSheet("background: transparent;")
        self.list_layout = QVBoxLayout(self.list_container)
        self.list_layout.setSpacing(10)
        self.list_layout.setAlignment(Qt.AlignmentFlag.AlignTop)

        self.scroll_area.setWidget(self.list_container)
        main_layout.addWidget(self.scroll_area)

    def refresh_diary(self):
        """Асинхронная перезагрузка списка записей с учетом выбранного фильтра."""
        status_id = self.status_filter.currentData()
        self.count_label.setText("Загрузка записей...")
        self._clear_list()

        self.worker = ApiWorker(get_user_diary, status_id)
        self.worker.succeeded.connect(self._render_entries)
        self.worker.error.connect(self._on_error)
        self.worker.start()

    def _render_entries(self, entries: List[Dict[str, Any]]):
        self._clear_list()
        if not entries:
            self.count_label.setText("В дневнике пока нет записей с данным статусом.")
            return

        self.count_label.setText(f"Всего записей: {len(entries)}")
        for entry in entries:
            card = DiaryItemCard(entry=entry, on_refresh_needed=self.refresh_diary)
            self.list_layout.addWidget(card)

    def _clear_list(self):
        while self.list_layout.count():
            item = self.list_layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()

    def _on_error(self, err_msg: str):
        self.count_label.setText(f"Ошибка загрузки дневника: {err_msg}")
