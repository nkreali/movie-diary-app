from typing import Dict, Any, Optional
from PyQt6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QGridLayout,
    QLabel,
    QPushButton,
    QCheckBox,
    QScrollArea,
    QFrame,
    QProgressBar,
    QTableWidget,
    QTableWidgetItem,
    QHeaderView
)
from PyQt6.QtCore import Qt, QDate
from src.api.endpoints import get_analytics
from src.workers.task_runner import ApiWorker
from src.components.clickable_date_edit import ClickableDateEdit


class KpiCard(QFrame):
    """Карточка ключевого показателя (KPI) с заголовком и крупным значением."""

    def __init__(self, title: str, value: str = "—", subtitle: str = "", parent=None):
        super().__init__(parent)
        self.setObjectName("MediaCard")
        self.setFixedHeight(105)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(4)

        title_label = QLabel(title)
        title_label.setStyleSheet("color: #949BA4; font-size: 12px; font-weight: 500;")
        layout.addWidget(title_label)

        self.value_label = QLabel(value)
        self.value_label.setStyleSheet("color: #FFFFFF; font-size: 22px; font-weight: bold;")
        layout.addWidget(self.value_label)

        self.sub_label = QLabel(subtitle)
        self.sub_label.setStyleSheet("color: #5865F2; font-size: 11px;")
        layout.addWidget(self.sub_label)
        layout.addStretch()

    def set_data(self, value: str, subtitle: str = ""):
        self.value_label.setText(value)
        self.sub_label.setText(subtitle)


class AnalyticsView(QWidget):
    """Экран комплексной аналитики и отчетов пользователя."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._init_ui()
        self.refresh_analytics()

    def _init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(24, 20, 24, 20)
        main_layout.setSpacing(16)

        # 1. Верхняя панель: заголовок и фильтры периода
        top_bar = QHBoxLayout()
        top_bar.setSpacing(12)

        title = QLabel("Аналитика просмотров")
        title.setStyleSheet("font-size: 18px; font-weight: bold; color: #FFFFFF;")
        top_bar.addWidget(title)
        top_bar.addStretch()

        self.filter_enable_cb = QCheckBox("Фильтр по датам")
        # Фильтр включён по умолчанию: период, который виден в полях ниже, — это
        # ровно тот период, за который построены показатели на экране. Раньше
        # выключенная галочка молча выбрасывала выбранные даты из запроса,
        # поэтому экран показывал данные за всё время.
        self.filter_enable_cb.setChecked(True)
        self.filter_enable_cb.stateChanged.connect(self._toggle_date_inputs)
        top_bar.addWidget(self.filter_enable_cb)

        top_bar.addWidget(QLabel("С:"))
        self.from_date_edit = ClickableDateEdit()
        self.from_date_edit.setDate(QDate.currentDate().addMonths(-6))
        self.from_date_edit.setFixedHeight(32)
        self.from_date_edit.dateChanged.connect(self._on_period_edited)
        top_bar.addWidget(self.from_date_edit)

        top_bar.addWidget(QLabel("По:"))
        self.to_date_edit = ClickableDateEdit()
        self.to_date_edit.setDate(QDate.currentDate())
        self.to_date_edit.setFixedHeight(32)
        self.to_date_edit.dateChanged.connect(self._on_period_edited)
        top_bar.addWidget(self.to_date_edit)

        apply_btn = QPushButton("Применить")
        apply_btn.setFixedHeight(32)
        apply_btn.clicked.connect(self.refresh_analytics)
        top_bar.addWidget(apply_btn)

        # Подпись с периодом, за который реально построены показатели на экране.
        self.period_label = QLabel()
        self.period_label.setStyleSheet("color: #949BA4; font-size: 12px;")
        top_bar.addWidget(self.period_label)

        main_layout.addLayout(top_bar)

        # Прокручиваемый контейнер контента
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("QScrollArea { border: none; background: transparent; }")

        content_widget = QWidget()
        content_widget.setStyleSheet("background: transparent;")
        self.content_layout = QVBoxLayout(content_widget)
        self.content_layout.setContentsMargins(0, 0, 0, 0)
        self.content_layout.setSpacing(20)

        # 2. Сетка KPI плашек
        kpi_grid = QGridLayout()
        kpi_grid.setSpacing(12)

        self.kpi_total = KpiCard("ВСЕГО СЕАНСОВ", "0", "Включая пересмотры")
        self.kpi_completed = KpiCard("ПРОСМОТРЕНО", "0", "0 фильмов / 0 сериалов")
        self.kpi_duration = KpiCard("ВРЕМЯ ПРОСМОТРА", "0 ч.", "0 мин.")
        self.kpi_rating = KpiCard("СРЕДНИЙ БАЛЛ", "—", "По личным оценкам")

        kpi_grid.addWidget(self.kpi_total, 0, 0)
        kpi_grid.addWidget(self.kpi_completed, 0, 1)
        kpi_grid.addWidget(self.kpi_duration, 0, 2)
        kpi_grid.addWidget(self.kpi_rating, 0, 3)
        self.content_layout.addLayout(kpi_grid)

        # 3. Нижний блок: Топ жанров (слева) и Распределение оценок (справа)
        charts_layout = QHBoxLayout()
        charts_layout.setSpacing(16)

        # Левый блок: Жанры
        genres_box = QFrame()
        genres_box.setObjectName("MediaCard")
        genres_vbox = QVBoxLayout(genres_box)
        genres_vbox.setContentsMargins(16, 16, 16, 16)
        genres_vbox.setSpacing(10)

        genres_title = QLabel("ТОП-5 ЖАНРОВ")
        genres_title.setStyleSheet("font-size: 13px; font-weight: bold; color: #DBDEE1;")
        genres_vbox.addWidget(genres_title)

        self.genres_table = QTableWidget()
        self.genres_table.setColumnCount(3)
        self.genres_table.setHorizontalHeaderLabels(["Жанр", "Просмотров", "Ср. балл"])
        self.genres_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.genres_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        self.genres_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        self.genres_table.verticalHeader().setVisible(False)
        self.genres_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.genres_table.setSelectionMode(QTableWidget.SelectionMode.NoSelection)
        self.genres_table.setStyleSheet(
            "QTableWidget { background-color: #1E1F22; border: none; border-radius: 6px; } "
            "QHeaderView::section { background-color: #141517; color: #949BA4; border: none; padding: 6px; }"
        )
        genres_vbox.addWidget(self.genres_table)
        charts_layout.addWidget(genres_box, stretch=1)

        # Правый блок: Распределение оценок (1–10)
        ratings_box = QFrame()
        ratings_box.setObjectName("MediaCard")
        self.ratings_vbox = QVBoxLayout(ratings_box)
        self.ratings_vbox.setContentsMargins(16, 16, 16, 16)
        self.ratings_vbox.setSpacing(6)

        ratings_title = QLabel("РАСПРЕДЕЛЕНИЕ ОЦЕНОК (1-10)")
        ratings_title.setStyleSheet("font-size: 13px; font-weight: bold; color: #DBDEE1;")
        self.ratings_vbox.addWidget(ratings_title)

        self.bars_container = QVBoxLayout()
        self.bars_container.setSpacing(4)
        self.ratings_vbox.addLayout(self.bars_container)
        charts_layout.addWidget(ratings_box, stretch=1)

        self.content_layout.addLayout(charts_layout)
        self.content_layout.addStretch()

        scroll.setWidget(content_widget)
        main_layout.addWidget(scroll)

        # Приводим поля дат и подпись периода в согласованное состояние.
        self._toggle_date_inputs()

    def _toggle_date_inputs(self, *_args):
        """Включает/выключает поля дат вместе с фильтром и обновляет подпись периода."""
        enabled = self.filter_enable_cb.isChecked()
        self.from_date_edit.setEnabled(enabled)
        self.to_date_edit.setEnabled(enabled)
        self._update_period_caption()

    def _on_period_edited(self, _date=None):
        """Любая правка даты означает, что выбранный период нужно применить."""
        if not self.filter_enable_cb.isChecked():
            # setChecked вызовет _toggle_date_inputs и включит поля дат
            self.filter_enable_cb.setChecked(True)
        else:
            self._update_period_caption()

    def _update_period_caption(self):
        """Показывает, за какой период показаны данные: за выбранный или за всё время."""
        if self.filter_enable_cb.isChecked():
            self.period_label.setText(
                "Период: {} — {}".format(
                    self.from_date_edit.date().toString("dd.MM.yyyy"),
                    self.to_date_edit.date().toString("dd.MM.yyyy"),
                )
            )
        else:
            self.period_label.setText("Период: всё время")

    def refresh_analytics(self):
        """Запуск фонового запроса к эндпоинту аналитики."""
        from_d = None
        to_d = None
        if self.filter_enable_cb.isChecked():
            from_d = self.from_date_edit.date().toString("yyyy-MM-dd")
            to_d = self.to_date_edit.date().toString("yyyy-MM-dd")

        self._update_period_caption()
        self.worker = ApiWorker(get_analytics, from_d, to_d)
        self.worker.succeeded.connect(self._render_analytics)
        self.worker.error.connect(self._on_error)
        self.worker.start()

    def _render_analytics(self, data: Dict[str, Any]):
        # Запросы идут в отдельных потоках: ответ на более старый запрос мог
        # прийти позже свежего и перетереть отфильтрованные данные данными
        # за всё время. Рисуем только ответ текущего (последнего) запроса.
        sender = self.sender()
        if sender is not None and sender is not self.worker:
            return

        summary = data.get("summary", {})
        top_genres = data.get("top_genres", [])
        ratings = data.get("rating_distribution", [])

        # 1. Заполнение KPI
        total_entries = summary.get("total_entries", 0)
        completed_m = summary.get("completed_movies", 0)
        completed_tv = summary.get("completed_tv_shows", 0)
        total_mins = summary.get("total_duration_minutes", 0)
        avg_rating = summary.get("average_rating")

        self.kpi_total.set_data(str(total_entries), "Всего записей")
        self.kpi_completed.set_data(
            str(completed_m + completed_tv),
            f"{completed_m} фил. / {completed_tv} сер."
        )

        hours = total_mins // 60
        mins = total_mins % 60
        days = round(hours / 24, 1)
        self.kpi_duration.set_data(f"{hours} ч. {mins} м.", f"≈ {days} дней просмотра")

        if avg_rating:
            self.kpi_rating.set_data(f"★ {avg_rating:.1f}", "Из 10 возможных")
        else:
            self.kpi_rating.set_data("—", "Нет оценок")

        # 2. Заполнение таблицы жанров
        self.genres_table.setRowCount(len(top_genres))
        for row, g in enumerate(top_genres):
            name_item = QTableWidgetItem(g.get("genre_name", ""))
            count_item = QTableWidgetItem(str(g.get("view_count", 0)))
            count_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)

            avg_val = g.get("average_rating")
            rate_str = f"★ {avg_val:.1f}" if avg_val else "—"
            rate_item = QTableWidgetItem(rate_str)
            rate_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)

            self.genres_table.setItem(row, 0, name_item)
            self.genres_table.setItem(row, 1, count_item)
            self.genres_table.setItem(row, 2, rate_item)

        # 3. Построение гистограммы оценок (1–10)
        while self.bars_container.count():
            item = self.bars_container.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
            elif item.layout():
                # Рекурсивно очищаем вложенные компоновщики строк
                sub_layout = item.layout()
                while sub_layout.count():
                    sub_item = sub_layout.takeAt(0)
                    if sub_item.widget():
                        sub_item.widget().deleteLater()

        # Создаем словарь существующих оценок {рейтинг: количество}
        rating_counts = {r["rating"]: r["rating_count"] for r in ratings}
        max_count = max(rating_counts.values()) if rating_counts else 1

        for score in range(10, 0, -1):
            count = rating_counts.get(score, 0)
            row_layout = QHBoxLayout()
            row_layout.setSpacing(8)

            lbl = QLabel(f"★ {score:2d}")
            lbl.setFixedWidth(36)
            lbl.setStyleSheet("color: #949BA4; font-size: 11px;")
            row_layout.addWidget(lbl)

            bar = QProgressBar()
            bar.setFixedHeight(12)
            bar.setTextVisible(False)
            bar.setRange(0, max_count if max_count > 0 else 1)
            bar.setValue(count)
            bar.setStyleSheet(
                "QProgressBar { background-color: #141517; border-radius: 6px; border: none; } "
                "QProgressBar::chunk { background-color: #5865F2; border-radius: 6px; }"
            )
            row_layout.addWidget(bar)

            cnt_lbl = QLabel(str(count))
            cnt_lbl.setFixedWidth(28)
            cnt_lbl.setStyleSheet("color: #DBDEE1; font-size: 11px;")
            cnt_lbl.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            row_layout.addWidget(cnt_lbl)

            self.bars_container.addLayout(row_layout)

    def _on_error(self, err_msg: str):
        print(f"Ошибка аналитики: {err_msg}")
