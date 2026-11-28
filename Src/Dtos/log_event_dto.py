from datetime import datetime, timezone

from Src.Core.validator import validator


class log_event_dto:
    """Параметры события журнала без зависимости источника от способа записи."""

    def __init__(self, operation: str, target: str, message: str, status: str = "success"):
        """Проверить параметры и зафиксировать время события в UTC."""
        for value in (operation, target, message, status):
            validator.validate(value, str)
        self._timestamp = datetime.now(timezone.utc)
        self._operation = operation
        self._target = target
        self._message = message
        self._status = status

    @property
    def timestamp(self) -> datetime:
        """Время выполнения операции."""
        return self._timestamp

    @property
    def operation(self) -> str:
        """Выполненная операция."""
        return self._operation

    @property
    def target(self) -> str:
        """Тип и код сущности, параметр настроек или путь запроса."""
        return self._target

    @property
    def message(self) -> str:
        """Описание результата операции."""
        return self._message

    @property
    def status(self) -> str:
        """Результат операции или HTTP-код ответа."""
        return self._status
