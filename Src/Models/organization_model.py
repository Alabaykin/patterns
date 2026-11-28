from Src.Core.event_type import event_type
from Src.Dtos.log_event_dto import log_event_dto
from Src.Logics.observer import observer
from typing import Self
from Src.Core.abstract_entity import abstract_entity
from Src.Core.exception import arguments_exception


class organization_model(abstract_entity):
    """
    Модель организации (контрагента или филиала сети).
    """
    _inn: str = ""
    _bik: str = ""
    _account: str = ""
    _ownership_type: str = ""

    def __init__(self, name: str, inn: str, bik: str, account: str, ownership_type: str):
        """
        Инициализация организации.
        :param name: Наименование организации (до 50 символов)
        :param inn: ИНН организации (10 или 12 цифр)
        :param bik: БИК банка (9 цифр)
        :param account: Расчетный счет (20 цифр)
        :param ownership_type: Форма собственности (например, "ООО", "ИП")
        """
        self.name = name
        self.inn = inn
        self.bik = bik
        self.account = account
        self.ownership_type = ownership_type

    @classmethod
    def _create_from_fields(cls, fields: dict) -> Self:
        """
        Создание организации с обязательными реквизитами из данных.
        """
        return cls(
            cls._take_required_field(fields, "name"),
            cls._take_required_field(fields, "inn"),
            cls._take_required_field(fields, "bik"),
            cls._take_required_field(fields, "account"),
            cls._take_required_field(fields, "ownership_type"),
        )

    @property
    def inn(self) -> str:
        """
        ИНН организации (10 или 12 цифр).
        """
        return self._inn

    @inn.setter
    def inn(self, value: str) -> None:
        """
        Установка ИНН организации.
        """
        if not isinstance(value, str) or not value.strip().isdigit() or len(value.strip()) not in (10, 12):
            raise arguments_exception("ИНН должен состоять из 10 или 12 цифр", "inn")
        previous = self._inn
        self._inn = value.strip()
        self._notify_settings_change("inn", previous, self._inn)

    @property
    def bik(self) -> str:
        """
        БИК банка (9 цифр).
        """
        return self._bik

    @bik.setter
    def bik(self, value: str) -> None:
        """
        Установка БИК банка.
        """
        if not isinstance(value, str) or not value.strip().isdigit() or len(value.strip()) != 9:
            raise arguments_exception("БИК должен состоять ровно из 9 цифр", "bik")
        previous = self._bik
        self._bik = value.strip()
        self._notify_settings_change("bik", previous, self._bik)

    @property
    def account(self) -> str:
        """
        Расчетный счет (20 цифр).
        """
        return self._account

    @account.setter
    def account(self, value: str) -> None:
        """
        Установка расчетного счета.
        """
        if not isinstance(value, str) or not value.strip().isdigit() or len(value.strip()) != 20:
            raise arguments_exception("Счет должен состоять ровно из 20 цифр", "account")
        previous = self._account
        self._account = value.strip()
        self._notify_settings_change("account", previous, self._account)

    @property
    def ownership_type(self) -> str:
        """
        Форма собственности (например, 'ООО', 'ИП').
        """
        return self._ownership_type

    @ownership_type.setter
    def ownership_type(self, value: str) -> None:
        """
        Установка формы собственности.
        """
        if not isinstance(value, str) or not value.strip():
            raise arguments_exception("Форма собственности должна быть непустой строкой", "ownership_type")
        if len(value.strip()) > 50:
            raise arguments_exception("Форма собственности не должна превышать 50 символов", "ownership_type")
        previous = self._ownership_type
        self._ownership_type = value.strip()
        self._notify_settings_change("ownership_type", previous, self._ownership_type)


    @abstract_entity.name.setter
    def name(self, value: str) -> None:
        """Изменить имя организации и уведомить о смене действующих настроек."""
        previous = self.name
        abstract_entity.name.fset(self, value)
        self._notify_settings_change("name", previous, self.name)

    def _notify_settings_change(self, field_name: str, previous, current) -> None:
        """Отмечать изменения только карточки организации действующих настроек."""
        if getattr(self, "_notify_settings", False) and previous != current:
            observer.create(event_type.change_settings(), log_event_dto(
                "UPDATE", f"settings.organization.{field_name}", "Изменён параметр организации"
            ))
