from typing import Dict, Any, Callable
from PyQt6.QtWidgets import (
    QMainWindow,
    QWidget,
    QHBoxLayout,
    QVBoxLayout,
    QPushButton,
    QStackedWidget,
    QLabel,
    QButtonGroup,
    QDialog,
    QLineEdit,
    QMessageBox
)
from PyQt6.QtCore import Qt
from src.api.client import api_client
from src.api.endpoints import delete_current_user_account
from src.views.catalog_view import CatalogView
from src.views.diary_view import DiaryView
from src.views.analytics_view import AnalyticsView


class DeleteAccountDialog(QDialog):
    """Модальный диалог подтверждения удаления учетной записи с вводом пароля."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Подтверждение удаления аккаунта")
        self.setFixedSize(360, 210)
        self.setWindowFlags(self.windowFlags() & ~Qt.WindowType.WindowContextHelpButtonHint)
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(12)

        warn_label = QLabel("Это действие необратимо! Будут удалены все записи дневника и рецензии.")
        warn_label.setWordWrap(True)
        warn_label.setStyleSheet("color: #ED4245; font-size: 13px; font-weight: bold;")
        layout.addWidget(warn_label)

        layout.addWidget(QLabel("Введите ваш пароль для подтверждения:"))
        self.pwd_input = QLineEdit()
        self.pwd_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.pwd_input.setPlaceholderText("Текущий пароль")
        self.pwd_input.setFixedHeight(36)
        layout.addWidget(self.pwd_input)

        btn_layout = QHBoxLayout()
        cancel_btn = QPushButton("Отмена")
        cancel_btn.setObjectName("secondaryBtn")
        cancel_btn.clicked.connect(self.reject)

        self.confirm_btn = QPushButton("Удалить навсегда")
        self.confirm_btn.setStyleSheet("background-color: #DA373C; color: white;")
        self.confirm_btn.clicked.connect(self.accept)

        btn_layout.addWidget(cancel_btn)
        btn_layout.addWidget(self.confirm_btn)
        layout.addLayout(btn_layout)

    def get_password(self) -> str:
        return self.pwd_input.text()


class MainWindow(QMainWindow):
    """Главное окно персонального дневника кинофильмов и сериалов."""

    def __init__(self, user_profile: Dict[str, Any], on_logout: Callable[[], None]):
        super().__init__()
        self.user_profile = user_profile
        self.on_logout = on_logout

        self.setWindowTitle("Movie Diary — Персональный кинодневник")
        self.resize(1180, 760)
        self.setMinimumSize(960, 600)

        self._init_ui()

    def _init_ui(self):
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QHBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # 1. Боковая панель (Sidebar)
        sidebar = QWidget()
        sidebar.setObjectName("Sidebar")
        sidebar.setFixedWidth(230)
        sidebar_layout = QVBoxLayout(sidebar)
        sidebar_layout.setContentsMargins(14, 20, 14, 16)
        sidebar_layout.setSpacing(8)

        app_title = QLabel("🎬 Movie Diary")
        app_title.setStyleSheet("font-size: 18px; font-weight: bold; color: #FFFFFF; padding-bottom: 12px;")
        sidebar_layout.addWidget(app_title)

        # Группа навигационных кнопок
        self.nav_btn_group = QButtonGroup(self)
        self.nav_btn_group.setExclusive(True)

        self.diary_btn = self._create_nav_button("Мой дневник", 0, is_default=True)
        self.catalog_btn = self._create_nav_button("Поиск и каталог", 1)
        self.analytics_btn = self._create_nav_button("Аналитика", 2)

        sidebar_layout.addWidget(self.diary_btn)
        sidebar_layout.addWidget(self.catalog_btn)
        sidebar_layout.addWidget(self.analytics_btn)
        sidebar_layout.addStretch()

        # Блок информации о текущем пользователе
        user_box = QWidget()
        user_box.setStyleSheet("background-color: #1E1F22; border-radius: 8px; padding: 10px;")
        user_box_layout = QVBoxLayout(user_box)
        user_box_layout.setContentsMargins(8, 8, 8, 8)
        user_box_layout.setSpacing(4)

        username = self.user_profile.get("username", "Пользователь")
        email = self.user_profile.get("email", "")

        u_label = QLabel(username)
        u_label.setStyleSheet("color: #FFFFFF; font-weight: bold; font-size: 14px;")
        e_label = QLabel(email)
        e_label.setStyleSheet("color: #949BA4; font-size: 11px;")
        user_box_layout.addWidget(u_label)
        user_box_layout.addWidget(e_label)

        sidebar_layout.addWidget(user_box)

        # Кнопки выхода и удаления учетной записи
        logout_btn = QPushButton("Выйти из системы")
        logout_btn.setObjectName("secondaryBtn")
        logout_btn.setFixedHeight(34)
        logout_btn.clicked.connect(self._handle_logout)
        sidebar_layout.addWidget(logout_btn)

        delete_btn = QPushButton("Удалить профиль")
        delete_btn.setFixedHeight(24)
        delete_btn.setStyleSheet(
            "QPushButton { color: #ED4245; background-color: transparent; border: none; "
            "font-size: 12px; padding: 0px; margin-top: 4px; } "
            "QPushButton:hover { text-decoration: underline; background-color: transparent; }"
        )
        delete_btn.clicked.connect(self._handle_delete_account)
        sidebar_layout.addWidget(delete_btn)
        sidebar_layout.addSpacing(6)

        main_layout.addWidget(sidebar)

        # 2. Центральная область со стеком экранов
        self.pages_stack = QStackedWidget()
        self._init_pages()
        main_layout.addWidget(self.pages_stack)

    def _create_nav_button(self, text: str, page_index: int, is_default: bool = False) -> QPushButton:
        btn = QPushButton(text)
        btn.setCheckable(True)
        btn.setFixedHeight(40)
        if is_default:
            btn.setChecked(True)

        def on_click():
            self.pages_stack.setCurrentIndex(page_index)
            if page_index == 0 and hasattr(self, "diary_page") and isinstance(self.diary_page, DiaryView):
                self.diary_page.refresh_diary()
            elif page_index == 2 and hasattr(self, "analytics_page") and isinstance(self.analytics_page, AnalyticsView):
                self.analytics_page.refresh_analytics()

        btn.clicked.connect(on_click)
        self.nav_btn_group.addButton(btn)
        return btn

    def _init_pages(self):
        self.diary_page = DiaryView(self)
        self.catalog_page = CatalogView(self)
        self.analytics_page = AnalyticsView(self)

        self.pages_stack.addWidget(self.diary_page)
        self.pages_stack.addWidget(self.catalog_page)
        self.pages_stack.addWidget(self.analytics_page)

    def _create_placeholder_page(self, text: str) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        label = QLabel(text)
        label.setStyleSheet("font-size: 18px; color: #949BA4;")
        layout.addWidget(label)
        return page

    def _handle_logout(self):
        reply = QMessageBox.question(
            self,
            "Выход",
            "Вы действительно хотите выйти из учетной записи?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            api_client.clear_token()
            self.close()
            self.on_logout()

    def _handle_delete_account(self):
        dlg = DeleteAccountDialog(self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            password = dlg.get_password()
            if not password:
                QMessageBox.warning(self, "Ошибка", "Пароль не может быть пустым")
                return

            try:
                delete_current_user_account(password)
                QMessageBox.information(
                    self,
                    "Аккаунт удален",
                    "Ваша учетная запись и все связанные записи успешно удалены."
                )
                self.close()
                self.on_logout()
            except Exception as e:
                QMessageBox.critical(self, "Ошибка удаления", f"Не удалось удалить аккаунт:\n{str(e)}")