from dataclasses import dataclass
from datetime import datetime, timezone

from Src.Core.exception import arguments_exception
from Src.Dtos.filter_item_dto import filter_item_dto


@dataclass(init=False)
class filter_dto:
    """Условия фильтрации, применяемые совместно."""

    _filters: list[filter_item_dto]
    _recursive: bool
    _date_from: datetime | None
    _date_to: datetime | None

    def __init__(self, filters: list[filter_item_dto] = None, recursive: bool = True,
                 date_from: datetime | None = None, date_to: datetime | None = None):
        """Установить условия и период через проверяемые свойства."""
        self._date_from = None
        self._date_to = None
        self.filters = [] if filters is None else filters
        self.recursive = recursive
        self.date_from = date_from
        self.date_to = date_to

    @property
    def filters(self) -> list[filter_item_dto]:
        """Совместно применяемые условия."""
        return self._filters

    @filters.setter
    def filters(self, value: list[filter_item_dto]) -> None:
        """Установить отдельный список корректных условий."""
        if not isinstance(value, list) or any(not isinstance(item, filter_item_dto) for item in value):
            raise arguments_exception("Ожидается список условий фильтрации", "filters")
        self._filters = value.copy()

    @property
    def recursive(self) -> bool:
        """Искать совпадения также во вложенных моделях."""
        return self._recursive

    @recursive.setter
    def recursive(self, value: bool) -> None:
        """Проверить признак поиска во вложенных моделях."""
        if not isinstance(value, bool):
            raise arguments_exception("Ожидается логическое значение", "recursive")
        self._recursive = value

    @property
    def date_from(self) -> datetime | None:
        """Начало периода включительно."""
        return self._date_from

    @date_from.setter
    def date_from(self, value: datetime | None) -> None:
        """Установить начало периода, не нарушая порядок дат."""
        value = self.parse_date(value, "date_from")
        if value is not None and self._date_to is not None and value > self._date_to:
            raise arguments_exception("Начало периода позже окончания", "date_from")
        self._date_from = value

    @property
    def date_to(self) -> datetime | None:
        """Окончание периода включительно."""
        return self._date_to

    @date_to.setter
    def date_to(self, value: datetime | None) -> None:
        """Установить окончание периода, не нарушая порядок дат."""
        value = self.parse_date(value, "date_to")
        if value is not None and self._date_from is not None and value < self._date_from:
            raise arguments_exception("Начало периода позже окончания", "date_to")
        self._date_to = value

    def validate(self) -> None:
        """Проверить условия, в том числе добавленные в список после создания DTO."""
        self.filters = self.filters
        self.recursive = self.recursive
        for item in self.filters:
            item.validate()
        self.date_from = self.parse_date(self.date_from, "date_from")
        self.date_to = self.parse_date(self.date_to, "date_to")
        if self.date_from is not None and self.date_to is not None and self.date_from > self.date_to:
            raise arguments_exception("Начало периода позже окончания", "date_from")

    @staticmethod
    def parse_date(value, field_name: str) -> datetime | None:
        """Привести ISO-дату к UTC; дата без часового пояса считается UTC."""
        if value is None:
            return None
        if isinstance(value, str):
            try:
                value = datetime.fromisoformat(value)
            except ValueError as error:
                raise arguments_exception("Некорректная ISO-дата", field_name) from error
        if not isinstance(value, datetime):
            raise arguments_exception("Ожидается ISO-дата", field_name)
        if value.tzinfo is None:
            value = value.replace(tzinfo=timezone.utc)
        return value.astimezone(timezone.utc)

    @classmethod
    def from_dict(cls, data: dict) -> "filter_dto":
        """Восстановить DTO через общую фабрику, как остальные модели проекта."""
        from Src.Logics.deserialize_factory import deserialize_factory
        return deserialize_factory().deserialize_as(cls, data)
