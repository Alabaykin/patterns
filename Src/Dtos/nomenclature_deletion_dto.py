from Src.Core.abstract_entity import abstract_entity
from Src.Core.exception import arguments_exception
from Src.Core.validator import validator
from Src.Dtos.log_event_dto import log_event_dto
from Src.Models.nomenclature_model import nomenclature_model


class nomenclature_deletion_dto:
    """DTO с контекстом удаления номенклатуры, подготовленными заменами и событиями журнала."""

    __ingredient: nomenclature_model
    __owners: list[abstract_entity]
    __replacements: dict[str, abstract_entity]
    __log_events: list[log_event_dto]

    def __init__(self, ingredient: nomenclature_model, owners: list[abstract_entity]):
        """Проверить и сохранить удаляемую номенклатуру и список прямых владельцев ссылок."""
        self.ingredient = ingredient
        self.owners = owners
        self.__replacements = {}
        self.__log_events = []

    @property
    def ingredient(self) -> nomenclature_model:
        """Удаляемая номенклатура."""
        return self.__ingredient

    @ingredient.setter
    def ingredient(self, value: nomenclature_model) -> None:
        """Установить удаляемую номенклатуру с проверкой типа."""
        validator.validate(value, nomenclature_model)
        self.__ingredient = value

    @property
    def owners(self) -> list[abstract_entity]:
        """Копия списка сущностей, прямо ссылающихся на номенклатуру."""
        return list(self.__owners)

    @owners.setter
    def owners(self, value: list[abstract_entity]) -> None:
        """Установить список владельцев прямых ссылок с проверкой каждого элемента."""
        validator.validate(value, list)
        for item in value:
            if not isinstance(item, abstract_entity):
                raise arguments_exception("Ожидается список доменных сущностей", "owners")
        self.__owners = list(value)

    @property
    def replacements(self) -> dict[str, abstract_entity]:
        """Копия словаря подготовленных замен по идентификатору сущности."""
        return dict(self.__replacements)

    @property
    def log_events(self) -> list[log_event_dto]:
        """Копия списка событий журнала, подготовленных наблюдателем."""
        return list(self.__log_events)

    def add_replacement(self, owner: abstract_entity, replacement: abstract_entity, log_event: log_event_dto) -> None:
        """Зарегистрировать подготовленную замену сущности и соответствующее событие журнала."""
        validator.validate(owner, abstract_entity)
        validator.validate(replacement, abstract_entity)
        validator.validate(log_event, log_event_dto)
        if type(owner) is not type(replacement):
            raise arguments_exception("Тип замены должен совпадать с типом исходной сущности", "replacement")
        self.__replacements[owner.id] = replacement
        self.__log_events.append(log_event)

    def is_fully_resolved(self, owner_ids: set[str]) -> bool:
        """Проверить, подготовлены ли замены для всех прямых владельцев ссылок."""
        validator.validate(owner_ids, set)
        return owner_ids == set(self.__replacements.keys())
