"""
Кастомный QDateEdit с надёжным открытием календаря по клику.

В PyQt6 на Windows QDateEdit.setCalendarPopup(True) не работает —
встроенный календарь либо не появляется, либо закрывается сразу.

Механика бага: внутри QDateEdit находится QLineEdit, который перехватывает
mousePressEvent на себя — родительский QDateEdit.mousePressEvent не вызывается
при клике по тексту. Решение: перехватывать событие через eventFilter
на внутреннем lineEdit().
"""

from PyQt6.QtWidgets import QDateEdit, QCalendarWidget, QDialog, QVBoxLayout
from PyQt6.QtCore import Qt, QDate, QEvent


class ClickableDateEdit(QDateEdit):
    """QDateEdit, который открывает календарь при левом клике по тексту."""

    def __init__(self, parent=None):
        super().__init__(parent)
        # Перехватываем события внутреннего QLineEdit, т.к. он «съедает»
        # mousePressEvent раньше, чем он доходит до QDateEdit.
        self.lineEdit().installEventFilter(self)

    def eventFilter(self, obj, event):
        if obj is self.lineEdit() and event.type() == QEvent.Type.MouseButtonPress:
            if event.button() == Qt.MouseButton.LeftButton:
                self._show_calendar_popup()
                event.accept()
                return True  # событие съедено — календарь не откроется дважды
        return super().eventFilter(obj, event)

    def _show_calendar_popup(self):
        dlg = QDialog(self)
        dlg.setWindowTitle("Выберите дату")
        dlg.setModal(True)
        layout = QVBoxLayout(dlg)
        cal = QCalendarWidget(dlg)
        cal.setSelectedDate(self.date())
        cal.clicked.connect(lambda d: self._on_date_picked(d, dlg))
        layout.addWidget(cal)
        dlg.adjustSize()
        # Позиционируем диалог под виджетом
        dlg.move(self.mapToGlobal(self.rect().bottomLeft()))
        dlg.exec()

    def _on_date_picked(self, date: QDate, dlg: QDialog):
        self.setDate(date)
        dlg.accept()
