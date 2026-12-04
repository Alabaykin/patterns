from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Self

from Src.Core.event_type import event_type
from Src.Core.validator import validator
from Src.Dtos.filter_dto import filter_dto
from Src.Dtos.log_level_enum import log_level_enum


@dataclass(init=False)
class log_event_dto:
    """Параметры события журнала без зависимости источника от способа записи."""

    _timestamp: datetime
    _event: str | None
    _operation: str
    _target: str
    _message: str
    _status: str

    _subsystems = {
        event_type.crud_operation(): "CRUD",
        event_type.recipe_cleanup(): "RECIPE",
        event_type.storage_operation(): "WAREHOUSE",
        event_type.web_request(): "WEB",
        event_type.change_settings(): "SETTINGS",
        event_type.load_settings(): "SETTINGS",
    }

    @classmethod
    def supports_event(cls, event: str) -> bool:
        """Проверить, относится ли тип события к журналу операций."""
        return event in cls._subsystems

    def __init__(self, operation: str, target: str, message: str, status: str = "success",
                 timestamp: datetime | str | None = None, event: str | None = None):
        """Проверить данные новой операции или восстановленной записи журнала."""
        for value in (operation, target, message, status):
            validator.validate(value, str)
        if event is not None:
            validator.validate(event, str)
        self._timestamp = filter_dto.parse_date(timestamp, "timestamp") or datetime.now(timezone.utc)
        self._event = event
        self._operation = operation
        self._target = target
        self._message = message
        self._status = status

    def for_event(self, event: str) -> Self:
        """Вернуть запись с типом события, сохранив исходное время операции."""
        return type(self)(self.operation, self.target, self.message, self.status, self.timestamp, event)

    @property
    def event(self) -> str | None:
        """Тип события, полученный от наблюдателя."""
        return self._event

    @property
    def subsystem(self) -> str | None:
        """Подсистема, к которой относится событие."""
        return self._subsystems.get(self.event, self.event)

    @property
    def level(self) -> str:
        """Уровень сообщения, в том числе для ранее сохранённых записей."""
        if len(self.status) == 3 and self.status.isdecimal() and int(self.status) >= 400:
            return log_level_enum.ERROR.value
        if self.operation in ("READ", "GET", "HEAD", "OPTIONS"):
            return log_level_enum.DEBUG.value
        return log_level_enum.INFO.value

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
