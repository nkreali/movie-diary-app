from enum import IntEnum


class WatchStatus(IntEnum):
    PLANNED = 1
    IN_PROGRESS = 2
    COMPLETED = 3
    DROPPED = 4


STATUS_LABELS = {
    WatchStatus.COMPLETED: "Просмотрено",
    WatchStatus.IN_PROGRESS: "В процессе",
    WatchStatus.PLANNED: "Запланировано",
    WatchStatus.DROPPED: "Брошено",
}
