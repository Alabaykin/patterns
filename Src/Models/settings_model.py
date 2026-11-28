from Src.Core.event_type import event_type
from Src.Dtos.log_event_dto import log_event_dto
from Src.Logics.observer import observer
from Src.Core.abstract_entity import abstract_entity
from Src.Core.validator import validator
from Src.Models.organization_model import organization_model
from Src.Dtos.report_type_enum import report_type_enum
from Src.Core.exception import arguments_exception


class settings_model(abstract_entity):
    """Настройки приложения, восстанавливаемые общим механизмом доменных моделей."""

    def __init__(self):
        """Задать имя модели настроек и безопасные значения по умолчанию."""
        self.name = "Настройки"

    @classmethod
    def _create_from_fields(cls, fields: dict):
        """Создать настройки до заполнения свойств общим from_dict."""
        return cls()

    # Карточка организации
    __organization: organization_model = None
    # Наименование руководителя
    __boss_name: str = ""
    # Наименование главного бухгалтера
    __account_name: str = ""

    """
    Карточка организации
    """
    @property
    def organization(self) -> organization_model:
        return self.__organization

    @organization.setter
    def organization(self, value: organization_model) -> None:
        validator.validate(value, organization_model)
        previous = self.__organization
        if getattr(self, "_notify_enabled", False):
            if previous is not None:
                previous._notify_settings = False
            value._notify_settings = True
        self.__organization = value
        self._notify_change("organization", previous, self.__organization)

    def _notify_change(self, field_name: str, previous, current) -> None:
        """Сообщать только об изменении действующих, а не собираемых настроек."""
        if getattr(self, "_notify_enabled", False) and (previous != current or field_name == "organization" and previous is not current):
            observer.create(event_type.change_settings(), log_event_dto(
                "UPDATE", f"settings.{field_name}", "Изменён параметр настроек"
            ))

    @property
    def company(self) -> organization_model:
        """
        Алиас для карточки организации
        """
        return self.__organization

    @company.setter
    def company(self, value: organization_model) -> None:
        self.organization = value

    """
    Наименование руководителя
    """
    @property
    def boss_name(self) -> str:
        return self.__boss_name

    @boss_name.setter
    def boss_name(self, value: str) -> None:
        validator.validate(value, str, 255)
        previous = self.__boss_name
        self.__boss_name = value.strip()
        self._notify_change("boss_name", previous, self.__boss_name)

    """
    Наименование главного бухгалтера
    """
    @property
    def account_name(self) -> str:
        return self.__account_name

    @account_name.setter
    def account_name(self, value: str) -> None:
        validator.validate(value, str, 255)
        previous = self.__account_name
        self.__account_name = value.strip()
        self._notify_change("account_name", previous, self.__account_name)

    """
    Флаг первого старта
    """
    __is_first: bool = True

    @property
    def is_first(self) -> bool:
        return self.__is_first

    @is_first.setter
    def is_first(self, value: bool) -> None:
        validator.validate(value, bool)
        previous = self.__is_first
        self.__is_first = value
        self._notify_change("is_first", previous, self.__is_first)

    """
    Формат отчета по умолчанию
    """
    __response_format: report_type_enum = report_type_enum.TXT

    @property
    def response_format(self) -> report_type_enum:
        return self.__response_format

    @response_format.setter
    def response_format(self, value: report_type_enum) -> None:
        if isinstance(value, str):
            key = value.strip().upper()
            if key == "MD":
                key = "MARKDOWN"
            try:
                value = report_type_enum[key]
            except KeyError as error:
                raise arguments_exception("Неизвестный формат отчёта", "response_format") from error
        validator.validate(value, report_type_enum)
        previous = self.__response_format
        self.__response_format = value
        self._notify_change("response_format", previous, self.__response_format)

    @property
    def format(self) -> report_type_enum:
        """
        Алиас для формата отчета (перечисление report_type_enum).
        """
        return self.__response_format

    @format.setter
    def format(self, value: report_type_enum) -> None:
        self.response_format = value
