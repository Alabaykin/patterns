from dataclasses import dataclass
from datetime import datetime
from math import isfinite

from Src.Core.exception import arguments_exception
from Src.Dtos.filter_type_enum import filter_type_enum


@dataclass
class filter_item_dto:
    """Поле, операция, значение и необязательный тип модели для сравнения."""

    field_name: str
    filter_type: filter_type_enum = filter_type_enum.EQUALS
    value: object = ""
    model_type: str = ""

    def __post_init__(self):
        self.validate()

    def validate(self) -> None:
        """Проверить синтаксис пути; наличие свойства определяет сам прототип."""
        if not isinstance(self.field_name, str) or not all(
            part.isidentifier() and not part.startswith("_") for part in self.field_name.split(".")
        ):
            raise arguments_exception("Ожидается путь к публичному свойству", "field_name")
        if not isinstance(self.model_type, str):
            raise arguments_exception("Тип модели должен быть строкой", "model_type")
        try:
            self.filter_type = filter_type_enum(self.filter_type)
        except (ValueError, TypeError) as error:
            raise arguments_exception("Неизвестная операция фильтрации", "filter_type") from error
        if self.value is not None and not isinstance(self.value, (str, bool, int, float, datetime)):
            raise arguments_exception("Ожидается скалярное значение фильтра", "value")
        if isinstance(self.value, str) and not self.value:
            raise arguments_exception("Значение фильтра не должно быть пустым", "value")
        if isinstance(self.value, (int, float)) and not isfinite(self.value):
            raise arguments_exception("Значение фильтра должно быть конечным", "value")
