from dataclasses import is_dataclass
from inspect import signature, Parameter
from typing import get_args, get_origin, get_type_hints

from Src.Core.abstract_deserializer import abstract_deserializer
from Src.Core.exception import arguments_exception
from Src.Logics.convert_factory import convert_factory

class dto_deserializer(abstract_deserializer):
    """Общий обработчик DTO: параметры берутся из конструктора модели."""

    def __init__(self, model_type: type, factory):
        super().__init__(model_type)
        self.__factory = factory

    def deserialize(self, data: dict) -> object:
        """Восстановить вложенные DTO той же фабрикой и вызвать конструктор."""
        model = self.model_type
        if not isinstance(data, dict) or data.get("type") != f"{model.__module__}.{model.__qualname__}":
            raise arguments_exception("Тип JSON не соответствует DTO", "type")
        definitions = signature(model).parameters
        computed = {
            name for cls in model.__mro__ for name, value in vars(cls).items()
            if isinstance(value, property) and value.fset is None
            and name not in definitions and not name.startswith("_")
        }
        if data.keys() - definitions.keys() - computed - {"type"}:
            raise arguments_exception("Неизвестное поле DTO", "data")
        hints = get_type_hints(model.__init__)
        values = {}
        for name, definition in definitions.items():
            if name not in data:
                if definition.default is Parameter.empty:
                    raise arguments_exception("Отсутствует обязательное поле DTO", name)
                continue
            value = data[name]
            hint = hints.get(name)
            if get_origin(hint) is list and is_dataclass(get_args(hint)[0]):
                if not isinstance(value, list):
                    raise arguments_exception("Ожидается список DTO", name)
                value = [self.__factory.deserialize_as(get_args(hint)[0], item) for item in value]
            else:
                value = self.__factory.deserialize(value)
            values[name] = value
        result = model(**values)
        for name in computed & data.keys():
            if convert_factory().serialize(getattr(result, name)) != data[name]:
                raise arguments_exception("Противоречивое вычисляемое поле DTO", name)
        return result
