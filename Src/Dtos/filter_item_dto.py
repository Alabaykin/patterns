from dataclasses import dataclass
from datetime import datetime
from math import isfinite

from Src.Core.exception import arguments_exception
from Src.Dtos.filter_type_enum import filter_type_enum


@dataclass(init=False)
class filter_item_dto:
    """Поле, операция, значение и необязательный тип модели для сравнения."""

    _field_name: str
    _filter_type: filter_type_enum
    _value: object
    _model_type: str

    def __init__(self, field_name: str, filter_type: filter_type_enum = filter_type_enum.EQUALS,
                 value: object = "", model_type: str = ""):
        """Создать условие через проверяемые свойства."""
        self.field_name = field_name
        self.filter_type = filter_type
        self.value = value
        self.model_type = model_type

    @property
    def field_name(self) -> str:
        """Путь к публичному свойству модели."""
        return self._field_name

    @field_name.setter
    def field_name(self, value: str) -> None:
        """Проверить синтаксис пути к публичному свойству."""
        if not isinstance(value, str) or not all(
            part.isidentifier() and not part.startswith("_") for part in value.split(".")
        ):
            raise arguments_exception("Ожидается путь к публичному свойству", "field_name")
        self._field_name = value

    @property
    def filter_type(self) -> filter_type_enum:
        """Операция сравнения."""
        return self._filter_type

    @filter_type.setter
    def filter_type(self, value: filter_type_enum) -> None:
        """Преобразовать известное имя операции в перечисление."""
        try:
            self._filter_type = filter_type_enum(value)
        except (ValueError, TypeError) as error:
            raise arguments_exception("Неизвестная операция фильтрации", "filter_type") from error

    @property
    def value(self) -> object:
        """Искомое скалярное значение."""
        return self._value

    @value.setter
    def value(self, value: object) -> None:
        """Проверить тип и допустимость искомого значения."""
        if value is not None and not isinstance(value, (str, bool, int, float, datetime)):
            raise arguments_exception("Ожидается скалярное значение фильтра", "value")
        if isinstance(value, str) and not value:
            raise arguments_exception("Значение фильтра не должно быть пустым", "value")
        if isinstance(value, (int, float)) and not isfinite(value):
            raise arguments_exception("Значение фильтра должно быть конечным", "value")
        self._value = value

    @property
    def model_type(self) -> str:
        """Необязательный тип модели для поиска во вложенных структурах."""
        return self._model_type

    @model_type.setter
    def model_type(self, value: str) -> None:
        """Установить строковое ограничение типа модели."""
        if not isinstance(value, str):
            raise arguments_exception("Тип модели должен быть строкой", "model_type")
        self._model_type = value

    def validate(self) -> None:
        """Повторно проверить условие перед применением прототипа."""
        self.field_name = self.field_name
        self.filter_type = self.filter_type
        self.value = self.value
        self.model_type = self.model_type
