import json
import logging
from pathlib import Path
from threading import RLock

from Src.Core.abstract_abservable import abstract_abservable
from Src.Core.validator import validator
from Src.Dtos.log_event_dto import log_event_dto
from Src.Logics.convert_factory import convert_factory
from Src.Logics.observer import observer


class log_service(abstract_abservable):
    """Подписчик событий, записывающий каждую операцию отдельной строкой JSON."""

    def __init__(self, file_name: str = "logs/app.log"):
        """Подготовить путь журнала и подписаться на события приложения."""
        validator.validate(file_name, str)
        self.__file_name = Path(file_name)
        self.__file_name.parent.mkdir(parents=True, exist_ok=True)
        self.__lock = RLock()
        observer.add(self)

    def handler(self, event_types: str, params: object = None) -> None:
        """Сериализовать DTO общим механизмом и дописать запись в UTF-8."""
        validator.validate(event_types, str)
        validator.validate(params, log_event_dto)
        record = {"event": event_types, **convert_factory().serialize(params)}
        try:
            with self.__lock:
                with self.__file_name.open("a", encoding="utf-8") as file:
                    file.write(json.dumps(record, ensure_ascii=False) + "\n")
        except OSError:
            logging.getLogger(__name__).exception("Не удалось записать журнал событий")
