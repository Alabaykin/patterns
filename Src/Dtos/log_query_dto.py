from dataclasses import dataclass
from datetime import datetime

from Src.Core.exception import arguments_exception
from Src.Core.validator import validator
from Src.Dtos.filter_dto import filter_dto
from Src.Dtos.log_event_dto import log_event_dto
from Src.Dtos.log_level_enum import log_level_enum


@dataclass(init=False)
class log_query_dto:
    """Условия отбора и порядок выдачи записей журнала."""

    _period: filter_dto
    _level: str | None
    _subsystem: str | None
    _sort_by: str
    _order: str

    def __init__(self, level: str | None = None, subsystem: str | None = None,
                 date_from: str | None = None, date_to: str | None = None,
                 sort_by: str = "timestamp", order: str = "desc"):
        if level is not None:
            validator.validate(level, str)
            if level not in log_level_enum.__members__:
                raise arguments_exception("Неизвестный уровень сообщения", "level")
        if subsystem is not None:
            validator.validate(subsystem, str)
        validator.validate(sort_by, str)
        if sort_by.startswith("_") or not isinstance(getattr(log_event_dto, sort_by, None), property):
            raise arguments_exception("Неизвестное поле сортировки журнала", "sort_by")
        validator.validate(order, str)
        if order not in ("asc", "desc"):
            raise arguments_exception("Ожидается asc или desc", "order")
        self._period = filter_dto(date_from=date_from, date_to=date_to)
        self._level = level
        self._subsystem = subsystem
        self._sort_by = sort_by
        self._order = order

    @property
    def level(self) -> str | None:
        return self._level

    @property
    def subsystem(self) -> str | None:
        return self._subsystem

    @property
    def date_from(self) -> datetime | None:
        return self._period.date_from

    @property
    def date_to(self) -> datetime | None:
        return self._period.date_to

    @property
    def sort_by(self) -> str:
        return self._sort_by

    @property
    def order(self) -> str:
        return self._order
