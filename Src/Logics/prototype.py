from datetime import datetime
from enum import Enum
from math import isfinite

from Src.Core.abstract_prototype import abstract_prototype
from Src.Core.abstract_entity import abstract_entity
from Src.Core.exception import arguments_exception
from Src.Core.validator import validator
from Src.Dtos.filter_dto import filter_dto
from Src.Dtos.filter_item_dto import filter_item_dto
from Src.Dtos.filter_type_enum import filter_type_enum


class prototype(abstract_prototype):
    """Общий прототип отбора моделей по их публичным свойствам."""

    def clone(self, filter: filter_dto) -> "prototype":
        """Создать отдельный список, сохраняя экземпляры доменных моделей."""
        validator.validate(filter, filter_dto)
        filter.validate()
        result = prototype(self._data)
        result._data = [item for item in self._data if self._matches(item, filter)]
        return result

    @staticmethod
    def _properties(source: abstract_entity) -> set[str]:
        """Собрать публичные свойства, включая свойства базовых классов."""
        return {
            name for cls in type(source).__mro__ for name, value in vars(cls).items()
            if isinstance(value, property) and not name.startswith("_")
        }

    @classmethod
    def _nodes(cls, source: abstract_entity):
        """Обойти вложенные модели и коллекции с защитой от повторов и циклов."""
        pending = [source]
        visited = set()
        while pending:
            item = pending.pop()
            if id(item) in visited:
                continue
            visited.add(id(item))
            if isinstance(item, abstract_entity):
                yield item
                pending.extend(getattr(item, name) for name in cls._properties(item))
            elif isinstance(item, dict):
                pending.extend(item.values())
            elif isinstance(item, (list, tuple, set)):
                pending.extend(item)

    @classmethod
    def _values(cls, source, path: list[str]) -> list:
        """Прочитать путь только через публичные свойства и элементы коллекций."""
        if isinstance(source, (list, tuple, set)):
            return [value for item in source for value in cls._values(item, path)]
        if not path:
            return [source]
        if not isinstance(source, abstract_entity) or path[0] not in cls._properties(source):
            return []
        return cls._values(getattr(source, path[0]), path[1:])

    @classmethod
    def _matches(cls, source: abstract_entity, filter: filter_dto) -> bool:
        """Найти все условия, при необходимости ограничив поиск типом вложенной модели."""
        if not isinstance(source, abstract_entity):
            raise arguments_exception("Ожидается доменная модель", "data")
        if not filter.filters:
            return True
        matched = set()
        nodes = cls._nodes(source) if filter.recursive else [source]
        for item in nodes:
            model = type(item)
            names = (model.__name__, model.__name__.removesuffix("_model"), item.type)
            for number, condition in enumerate(filter.filters):
                if number in matched or (condition.model_type and condition.model_type not in names):
                    continue
                if any(cls._compare(value, condition) for value in cls._values(item, condition.field_name.split("."))):
                    matched.add(number)
            if len(matched) == len(filter.filters):
                return True
        return False

    @staticmethod
    def _compare(actual, condition: filter_item_dto) -> bool:
        """Сравнить строки, числа, перечисления и даты без знания конкретной модели."""
        expected = condition.value
        if isinstance(actual, Enum):
            actual = actual.value
        if actual is not None and not isinstance(actual, (str, bool, int, float, datetime)):
            return False
        if condition.filter_type is filter_type_enum.LIKE:
            return actual is not None and expected is not None and str(expected) in str(actual)
        if isinstance(actual, datetime):
            actual = filter_dto.parse_date(actual, condition.field_name)
            expected = filter_dto.parse_date(expected, "value")
        elif isinstance(actual, (int, float)) and not isinstance(actual, bool):
            if isinstance(expected, bool) or expected is None:
                return False
            try:
                expected = float(expected)
            except (TypeError, ValueError):
                return False
            if not isfinite(expected):
                raise arguments_exception("Ожидается конечное число", "value")
        if condition.filter_type is filter_type_enum.EQUALS:
            return actual == expected
        if actual is None or expected is None:
            return False
        try:
            if condition.filter_type is filter_type_enum.LESS_THAN:
                return actual < expected
            if condition.filter_type is filter_type_enum.LESS_EQUALS:
                return actual <= expected
            if condition.filter_type is filter_type_enum.GREATER_THAN:
                return actual > expected
            return actual >= expected
        except TypeError:
            return False
