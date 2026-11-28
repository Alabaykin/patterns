from Src.Dtos.log_event_dto import log_event_dto
from Src.Logics.convert_factory import convert_factory
import json
from pathlib import Path

from Src.Core.abstract_manager import abstract_manager
from Src.Core.abstract_abservable import abstract_abservable
from Src.Core.event_type import event_type
from Src.Core.exception import arguments_exception, operation_exception
from Src.Models.settings_model import settings_model
from Src.Logics.deserialize_factory import deserialize_factory
from Src.Logics.observer import observer


class settings_manager(abstract_manager, abstract_abservable):
    """Загружает настройки общим десериализатором."""

    __default_file_name = Path(__file__).resolve().parents[2] / "settings.json"
    _settings: settings_model = None
    __is_loaded = False

    def __init__(self):
        """Подписать менеджер на сообщения без повторной инициализации настроек."""
        super().__init__()
        observer.add(self)

    def __new__(cls):
        """Получить единственный экземпляр менеджера настроек."""
        if not hasattr(cls, "instance"):
            cls.instance = super().__new__(cls)
        return cls.instance

    def load(self, file_name: str = "") -> None:
        """Прочитать файл и применить настройки только после полной успешной проверки."""
        if not isinstance(file_name, str):
            raise arguments_exception("Имя файла должно быть строкой", "file_name")
        path = file_name.strip() or self.__default_file_name
        try:
            with open(path, "r", encoding="utf-8") as file:
                data = json.load(file)
            candidate = deserialize_factory().deserialize(data)
            if not isinstance(candidate, settings_model):
                raise arguments_exception("Ожидается модель настроек", "type")
        except (OSError, UnicodeError, ValueError, arguments_exception) as error:
            raise operation_exception(f"Ошибка при загрузке настроек '{path}': {error}") from error
        self.__data = data
        self._apply(candidate)
        self.__is_loaded = True
        observer.create(event_type.load_settings(), log_event_dto("LOAD", str(path), "Загружены настройки"))

    def convert(self) -> bool:
        """Повторно преобразовать ранее прочитанные данные тем же десериализатором."""
        if not isinstance(self.__data, dict):
            return False
        candidate = deserialize_factory().deserialize(self.__data)
        if not isinstance(candidate, settings_model):
            raise arguments_exception("Ожидается модель настроек", "type")
        self._apply(candidate)
        return True

    def _apply(self, candidate: settings_model) -> None:
        """Применить готовую модель и сообщить об изменившихся параметрах."""
        previous = convert_factory().serialize(self._settings) if self._settings is not None else None
        if self._settings is None:
            self._settings = candidate
        else:
            if self._settings.organization is not None:
                self._settings.organization._notify_settings = False
            self._settings.replace_state(candidate)
        self._settings._notify_enabled = True
        if self._settings.organization is not None:
            self._settings.organization._notify_settings = True
        if previous is not None:
            current = convert_factory().serialize(self._settings)
            fields = [name for name in current if name not in ("id", "type") and previous.get(name) != current[name]]
            if fields:
                observer.create(event_type.change_settings(), log_event_dto(
                    "UPDATE", "settings", "Изменены параметры: " + ", ".join(fields)
                ))

    def handler(self, event_types: str, params: object = None) -> None:
        """Обработать сообщение о загрузке настроек, как в учебном примере."""
        if event_types == event_type.load_settings():
            print(f"Настройки {event_types}")

    @property
    def is_loaded(self) -> bool:
        """Признак успешной загрузки настроек."""
        return self.__is_loaded

    @property
    def settings(self) -> settings_model:
        """Последние успешно загруженные настройки."""
        return self._settings
