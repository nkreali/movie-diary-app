from typing import Any, Callable, Tuple, Dict
from PyQt6.QtCore import QCoreApplication, QThread, pyqtSignal, pyqtSlot


class NetworkThread(QThread):
    """Запрос может пережить виджет, но должен завершиться до выхода из приложения."""

    def __init__(self):
        app = QCoreApplication.instance()
        super().__init__(app)
        app.aboutToQuit.connect(self._wait_for_exit)
        self.finished.connect(self.deleteLater)

    @pyqtSlot()
    def _wait_for_exit(self):
        self.wait()


class ApiWorker(NetworkThread):
    """Поток для выполнения долгих сетевых запросов без блокировки интерфейса."""
    succeeded = pyqtSignal(object)
    error = pyqtSignal(str)

    def __init__(self, target_func: Callable, *args: Any, **kwargs: Any):
        super().__init__()
        self.target_func = target_func
        self.args: Tuple[Any, ...] = args
        self.kwargs: Dict[str, Any] = kwargs

    def run(self):
        try:
            result = self.target_func(*self.args, **self.kwargs)
            self.succeeded.emit(result)
        except Exception as e:
            self.error.emit(str(e))
