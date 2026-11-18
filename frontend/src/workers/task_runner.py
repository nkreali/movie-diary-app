from typing import Any, Callable, Tuple, Dict
from PyQt6.QtCore import QThread, pyqtSignal


class ApiWorker(QThread):
    """Поток для выполнения долгих сетевых запросов без блокировки интерфейса."""
    finished = pyqtSignal(object)
    error = pyqtSignal(str)

    def __init__(self, target_func: Callable, *args: Any, **kwargs: Any):
        super().__init__()
        self.target_func = target_func
        self.args: Tuple[Any, ...] = args
        self.kwargs: Dict[str, Any] = kwargs

    def run(self):
        try:
            result = self.target_func(*self.args, **self.kwargs)
            self.finished.emit(result)
        except Exception as e:
            self.error.emit(str(e))