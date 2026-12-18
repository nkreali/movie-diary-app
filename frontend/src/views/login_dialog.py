from PyQt6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QTabWidget,
    QWidget,
)
from PyQt6.QtCore import Qt
from src.api.endpoints import login_user, register_user
from src.workers.task_runner import ApiWorker


class LoginDialog(QDialog):
    """Модальное окно входа и регистрации пользователя."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Личный кинодневник — Авторизация")
        self.setFixedSize(420, 540)
        self.setWindowFlags(self.windowFlags() & ~Qt.WindowType.WindowContextHelpButtonHint)

        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(12)

        # Заголовок
        title_label = QLabel("Movie Diary")
        title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title_label.setStyleSheet("font-size: 22px; font-weight: bold; color: #FFFFFF;")
        layout.addWidget(title_label)

        # Вкладки Вход / Регистрация
        self.tabs = QTabWidget()
        self.tabs.addTab(self._create_login_tab(), "Вход")
        self.tabs.addTab(self._create_register_tab(), "Регистрация")
        layout.addWidget(self.tabs)

        # Метка статуса / ошибки
        self.error_label = QLabel("")
        self.error_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.error_label.setStyleSheet("color: #ED4245; font-size: 12px;")
        self.error_label.setWordWrap(True)
        self.error_label.setMinimumHeight(20)
        layout.addWidget(self.error_label)

    def _create_login_tab(self) -> QWidget:
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(12, 16, 12, 12)
        layout.setSpacing(8)

        self.login_username_input = QLineEdit()
        self.login_username_input.setPlaceholderText("Имя пользователя или email")
        self.login_username_input.setFixedHeight(36)

        self.login_password_input = QLineEdit()
        self.login_password_input.setPlaceholderText("Пароль")
        self.login_password_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.login_password_input.setFixedHeight(36)
        self.login_password_input.returnPressed.connect(self._handle_login)

        self.login_btn = QPushButton("Войти в аккаунт")
        self.login_btn.setFixedHeight(38)
        self.login_btn.clicked.connect(self._handle_login)

        layout.addWidget(QLabel("Логин:"))
        layout.addWidget(self.login_username_input)
        layout.addSpacing(6)
        layout.addWidget(QLabel("Пароль:"))
        layout.addWidget(self.login_password_input)
        layout.addStretch()
        layout.addWidget(self.login_btn)

        return widget

    def _create_register_tab(self) -> QWidget:
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(6)

        self.reg_username_input = QLineEdit()
        self.reg_username_input.setPlaceholderText("Логин (от 3 символов)")
        self.reg_username_input.setFixedHeight(34)

        self.reg_email_input = QLineEdit()
        self.reg_email_input.setPlaceholderText("name@example.com")
        self.reg_email_input.setFixedHeight(34)

        self.reg_password_input = QLineEdit()
        self.reg_password_input.setPlaceholderText("Пароль (от 6 символов)")
        self.reg_password_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.reg_password_input.setFixedHeight(34)

        self.reg_confirm_password_input = QLineEdit()
        self.reg_confirm_password_input.setPlaceholderText("Повторите пароль")
        self.reg_confirm_password_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.reg_confirm_password_input.setFixedHeight(34)
        self.reg_confirm_password_input.returnPressed.connect(self._handle_register)

        self.register_btn = QPushButton("Зарегистрироваться")
        self.register_btn.setFixedHeight(38)
        self.register_btn.clicked.connect(self._handle_register)

        layout.addWidget(QLabel("Логин:"))
        layout.addWidget(self.reg_username_input)
        layout.addWidget(QLabel("Email:"))
        layout.addWidget(self.reg_email_input)
        layout.addWidget(QLabel("Пароль:"))
        layout.addWidget(self.reg_password_input)
        layout.addWidget(QLabel("Подтверждение:"))
        layout.addWidget(self.reg_confirm_password_input)
        layout.addSpacing(6)
        layout.addWidget(self.register_btn)

        return widget

    def _set_loading(self, is_loading: bool, message: str = ""):
        self.login_btn.setEnabled(not is_loading)
        self.register_btn.setEnabled(not is_loading)
        self.tabs.setEnabled(not is_loading)
        self.error_label.setStyleSheet("color: #5865F2; font-size: 12px;" if is_loading else "color: #ED4245; font-size: 12px;")
        self.error_label.setText(message)

    def _handle_login(self):
        username = self.login_username_input.text().strip()
        password = self.login_password_input.text()

        if not username or not password:
            self.error_label.setText("Заполните логин и пароль")
            return

        self._set_loading(True, "Авторизация...")
        self.worker = ApiWorker(login_user, username, password)
        self.worker.succeeded.connect(self._on_login_success)
        self.worker.error.connect(self._on_error)
        self.worker.start()

    def _on_login_success(self, token: str):
        self._set_loading(False)
        self.accept()

    def _handle_register(self):
        username = self.reg_username_input.text().strip()
        email = self.reg_email_input.text().strip()
        password = self.reg_password_input.text()
        confirm_pwd = self.reg_confirm_password_input.text()

        if not username or not email or not password:
            self.error_label.setText("Заполните все обязательные поля")
            return

        if password != confirm_pwd:
            self.error_label.setText("Пароли не совпадают")
            return

        if len(password) < 6:
            self.error_label.setText("Пароль должен содержать минимум 6 символов")
            return

        self._set_loading(True, "Регистрация учетной записи...")
        self.worker = ApiWorker(register_user, username, email, password)
        self.worker.succeeded.connect(self._on_register_success)
        self.worker.error.connect(self._on_error)
        self.worker.start()

    def _on_register_success(self, _):
        username = self.reg_username_input.text().strip()
        password = self.reg_password_input.text()
        self.worker = ApiWorker(login_user, username, password)
        self.worker.succeeded.connect(self._on_login_success)
        self.worker.error.connect(self._on_error)
        self.worker.start()

    def _on_error(self, err_msg: str):
        self._set_loading(False)
        if "401" in err_msg:
            self.error_label.setText("Неверный логин или пароль")
        elif "400" in err_msg:
            self.error_label.setText("Пользователь с таким логином или email уже существует")
        elif "Connection" in err_msg or "Failed to connect" in err_msg:
            self.error_label.setText("Сервер FastAPI недоступен (проверьте порт 8000)")
        else:
            self.error_label.setText(f"Ошибка: {err_msg}")
