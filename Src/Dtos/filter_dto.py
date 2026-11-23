from dataclasses import dataclass, field
from datetime import datetime, timezone

from Src.Core.exception import arguments_exception
from Src.Dtos.filter_item_dto import filter_item_dto


@dataclass
class filter_dto:
    """Условия фильтрации, применяемые совместно."""

    filters: list[filter_item_dto] = field(default_factory=list)
    recursive: bool = True
    date_from: datetime | None = None
    date_to: datetime | None = None

    def __post_init__(self):
        self.validate()

    def validate(self) -> None:
        """Проверить условия и необязательный период количественной ОСВ."""
        if not isinstance(self.filters, list) or any(not isinstance(item, filter_item_dto) for item in self.filters):
            raise arguments_exception("Ожидается список условий фильтрации", "filters")
        if not isinstance(self.recursive, bool):
            raise arguments_exception("Ожидается логическое значение", "recursive")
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
