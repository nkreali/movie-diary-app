import sys
from PyQt6.QtWidgets import QApplication, QMessageBox
from src.config import ASSETS_DIR
from src.views.login_dialog import LoginDialog
from src.views.main_window import MainWindow
from src.api.endpoints import get_current_user_profile

app_instance = None
active_window = None


def launch_application():
    global active_window

    # 1. Запуск окна авторизации
    login_dialog = LoginDialog()
    if login_dialog.exec() != LoginDialog.DialogCode.Accepted:
        sys.exit(0)

    # 2. Получение профиля текущего пользователя
    try:
        user_profile = get_current_user_profile()
    except Exception as e:
        QMessageBox.critical(None, "Сетевая ошибка", f"Не удалось получить профиль:\n{str(e)}")
        sys.exit(1)

    # 3. Открытие главного окна
    active_window = MainWindow(user_profile=user_profile, on_logout=launch_application)
    active_window.show()


def main():
    global app_instance
    app_instance = QApplication(sys.argv)

    # Подключение таблицы стилей
    qss_file = ASSETS_DIR / "styles.qss"
    if qss_file.exists():
        with open(qss_file, "r", encoding="utf-8") as f:
            app_instance.setStyleSheet(f.read())

    launch_application()
    sys.exit(app_instance.exec())


if __name__ == "__main__":
    main()