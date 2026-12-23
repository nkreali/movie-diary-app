from datetime import date
from typing import Dict, Any, Optional
from PyQt6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QComboBox,
    QTextEdit,
    QPushButton,
    QMessageBox,
    QWidget
)
from PyQt6.QtCore import Qt, QDate
from src.api.endpoints import create_diary_entry
from src.watch_status import STATUS_LABELS, WatchStatus
from src.workers.task_runner import ApiWorker
from src.components.clickable_date_edit import ClickableDateEdit


class EntryDialog(QDialog):
    """Диалог добавления сеанса просмотра и отзыва в личный дневник."""

    def __init__(self, media_item: Dict[str, Any], parent=None):
        super().__init__(parent)
        self.media_item = media_item
        self.setWindowTitle(f"Добавить в дневник: {media_item.get('title')}")
        self.setFixedSize(460, 560)
        self.setWindowFlags(self.windowFlags() & ~Qt.WindowType.WindowContextHelpButtonHint)

        self._init_ui()
        self._on_status_changed()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(12)

        # 1. Заголовок фильма
        title_label = QLabel(self.media_item.get("title", ""))
        title_label.setStyleSheet("font-size: 16px; font-weight: bold; color: #FFFFFF;")
        title_label.setWordWrap(True)
        layout.addWidget(title_label)

        orig_title = self.media_item.get("original_title")
        if orig_title:
            orig_label = QLabel(orig_title)
            orig_label.setStyleSheet("color: #949BA4; font-size: 12px;")
            layout.addWidget(orig_label)

        # 2. Статус просмотра
        layout.addWidget(QLabel("Статус:"))
        self.status_combo = QComboBox()
        self.status_combo.setFixedHeight(34)
        for s_id, s_name in STATUS_LABELS.items():
            self.status_combo.addItem(s_name, s_id.value)
        self.status_combo.currentIndexChanged.connect(self._on_status_changed)
        layout.addWidget(self.status_combo)

        # 3. Даты просмотра
        self.dates_widget = QWidget()
        dates_layout = QHBoxLayout(self.dates_widget)
        dates_layout.setContentsMargins(0, 0, 0, 0)
        dates_layout.setSpacing(10)

        # Дата начала
        start_vbox = QVBoxLayout()
        start_vbox.addWidget(QLabel("Дата начала:"))
        self.start_date_edit = ClickableDateEdit()
        self.start_date_edit.setDate(QDate.currentDate())
        self.start_date_edit.setFixedHeight(34)
        start_vbox.addWidget(self.start_date_edit)
        dates_layout.addLayout(start_vbox)

        # Дата окончания
        end_vbox = QVBoxLayout()
        end_vbox.addWidget(QLabel("Дата окончания:"))
        self.end_date_edit = ClickableDateEdit()
        self.end_date_edit.setDate(QDate.currentDate())
        self.end_date_edit.setFixedHeight(34)
        end_vbox.addWidget(self.end_date_edit)
        dates_layout.addLayout(end_vbox)

        layout.addWidget(self.dates_widget)

        # 4. Личная оценка (1-10)
        self.rate_widget = QWidget()
        rate_layout = QHBoxLayout(self.rate_widget)
        rate_layout.setContentsMargins(0, 0, 0, 0)
        rate_layout.addWidget(QLabel("Личная оценка:"))
        self.rating_combo = QComboBox()
        self.rating_combo.setFixedHeight(34)
        self.rating_combo.addItem("Без оценки", None)
        for r in range(10, 0, -1):
            self.rating_combo.addItem(f"{r} из 10", r)
        rate_layout.addWidget(self.rating_combo)
        layout.addWidget(self.rate_widget)

        # 5. Текст рецензии / впечатлений
        self.review_label = QLabel("Рецензия / Заметки:")
        layout.addWidget(self.review_label)
        self.review_input = QTextEdit()
        self.review_input.setPlaceholderText("Опишите впечатления от просмотра...")
        layout.addWidget(self.review_input)

        # 6. Кнопки сохранения и отмены
        btn_layout = QHBoxLayout()
        cancel_btn = QPushButton("Отмена")
        cancel_btn.setObjectName("secondaryBtn")
        cancel_btn.setFixedHeight(36)
        cancel_btn.clicked.connect(self.reject)

        self.save_btn = QPushButton("Сохранить сеанс")
        self.save_btn.setFixedHeight(36)
        self.save_btn.clicked.connect(self._handle_save)

        btn_layout.addWidget(cancel_btn)
        btn_layout.addWidget(self.save_btn)
        layout.addLayout(btn_layout)

    def _on_status_changed(self):
        """Динамическое управление доступностью полей в зависимости от выбранного статуса."""
        status_id = self.status_combo.currentData()

        if status_id == WatchStatus.PLANNED:
            # «Запланировано»: даты, оценка и рецензия запрещены
            self.start_date_edit.setEnabled(False)
            self.end_date_edit.setEnabled(False)
            self.rating_combo.setCurrentIndex(0)
            self.rating_combo.setEnabled(False)
            self.review_input.clear()
            self.review_input.setEnabled(False)
        elif status_id == WatchStatus.IN_PROGRESS:
            # «В процессе»: дата начала активна, дата окончания отключена
            self.start_date_edit.setEnabled(True)
            self.end_date_edit.setEnabled(False)
            self.rating_combo.setEnabled(True)
            self.review_input.setEnabled(True)
        else:
            # «Просмотрено» / «Брошено»: обе даты и рецензии активны
            self.start_date_edit.setEnabled(True)
            self.end_date_edit.setEnabled(True)
            self.rating_combo.setEnabled(True)
            self.review_input.setEnabled(True)

        # Визуальное затемнение отключённых полей дат
        gray_style = "QDateEdit:disabled { color: #5A5A5A; background-color: #1A1A1C; }"
        self.start_date_edit.setStyleSheet(gray_style)
        self.end_date_edit.setStyleSheet(gray_style)

    def _validate_dates(self, status_id: int) -> bool:
        """Проверка логической корректности указанных дат."""
        start = self.start_date_edit.date()
        end = self.end_date_edit.date()

        # Для статусов, где указаны обе даты (Просмотрено, Брошено)
        if status_id in (WatchStatus.COMPLETED, WatchStatus.DROPPED):
            if start > end:
                QMessageBox.warning(
                    self,
                    "Некорректные даты",
                    "Дата начала просмотра не может быть позже даты окончания!"
                )
                return False
        return True

    def _handle_save(self):
        status_id = self.status_combo.currentData()

        # Проверка дат перед формированием запроса
        if not self._validate_dates(status_id):
            return

        # Для «Запланировано» даты не передаются
        if status_id == WatchStatus.PLANNED:
            start_date_str = None
            end_date_str = None
            rating_val = None
            review_text = None
        elif status_id == WatchStatus.IN_PROGRESS:
            start_date_str = self.start_date_edit.date().toString("yyyy-MM-dd")
            end_date_str = None
            rating_val = self.rating_combo.currentData()
            review_text = self.review_input.toPlainText().strip() or None
        else:
            start_date_str = self.start_date_edit.date().toString("yyyy-MM-dd")
            end_date_str = self.end_date_edit.date().toString("yyyy-MM-dd")
            rating_val = self.rating_combo.currentData()
            review_text = self.review_input.toPlainText().strip() or None

        payload = {
            "tmdb_id": self.media_item["tmdb_id"],
            "media_type": self.media_item.get("media_type", "movie"),
            "status_id": status_id,
            "start_date": start_date_str,
            "end_date": end_date_str,
            "rating": rating_val,
            "review_text": review_text
        }

        self.save_btn.setEnabled(False)
        self.save_btn.setText("Сохранение...")

        self.worker = ApiWorker(create_diary_entry, payload)
        self.worker.succeeded.connect(self._on_success)
        self.worker.error.connect(self._on_error)
        self.worker.start()

    def _on_success(self, _):
        QMessageBox.information(self, "Успешно", "Произведение успешно добавлено в ваш дневник!")
        self.accept()

    def _on_error(self, err_msg: str):
        self.save_btn.setEnabled(True)
        self.save_btn.setText("Сохранить сеанс")
        QMessageBox.critical(self, "Ошибка сохранения", f"Не удалось сохранить запись:\n{err_msg}")
