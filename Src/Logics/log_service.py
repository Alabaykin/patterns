import json
import logging
from operator import attrgetter
from pathlib import Path
from threading import RLock

from Src.Core.abstract_abservable import abstract_abservable
from Src.Core.event_type import event_type
from Src.Core.exception import arguments_exception, operation_exception
from Src.Core.validator import validator
from Src.Dtos.log_event_dto import log_event_dto
from Src.Dtos.log_query_dto import log_query_dto
from Src.Dtos.report_data_dto import report_data_dto
from Src.Dtos.report_table_dto import report_table_dto
from Src.Logics.convert_factory import convert_factory
from Src.Logics.deserialize_factory import deserialize_factory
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
        if event_types == event_type.deleting_nomenclature():
            return
        validator.validate(params, log_event_dto)
        record = convert_factory().serialize(params.for_event(event_types))
        try:
            with self.__lock:
                with self.__file_name.open("a", encoding="utf-8") as file:
                    file.write(json.dumps(record, ensure_ascii=False) + "\n")
        except OSError:
            logging.getLogger(__name__).exception("Не удалось записать журнал событий")

    def read(self, query: log_query_dto) -> list[log_event_dto]:
        """Прочитать журнал, применить фильтры и отсортировать результат."""
        validator.validate(query, log_query_dto)
        try:
            with self.__lock:
                lines = self.__file_name.read_text(encoding="utf-8").split("\n")
        except FileNotFoundError:
            return []
        except (OSError, UnicodeError) as error:
            raise operation_exception("Не удалось прочитать журнал событий") from error

        factory = deserialize_factory()
        matches = []
        for number, line in enumerate(lines, start=1):
            if not line.strip():
                continue
            try:
                data = json.loads(line)
                if not isinstance(data, dict) or data.get("event") is None or not isinstance(data.get("timestamp"), str):
                    raise arguments_exception("В записи нужны тип события и время", "data")
                record = factory.deserialize_as(log_event_dto, data)
            except (ValueError, arguments_exception) as error:
                raise operation_exception(f"Некорректная запись журнала в строке {number}") from error
            if query.level is not None and record.level != query.level:
                continue
            if query.subsystem is not None and record.subsystem != query.subsystem:
                continue
            if query.date_from is not None and record.timestamp < query.date_from:
                continue
            if query.date_to is not None and record.timestamp > query.date_to:
                continue
            matches.append(record)
        return sorted(matches, key=attrgetter(query.sort_by), reverse=query.order == "desc")

    @staticmethod
    def report_data(records: list[log_event_dto]) -> report_data_dto:
        """Представить отобранные записи одной таблицей отчёта."""
        table = report_table_dto(
            "События",
            ["Период", "Название подсистемы", "Тип сообщения", "Сообщение"],
            [[record.timestamp.isoformat(), record.subsystem, record.level, record.message]
             for record in records],
        )
        return report_data_dto("Журнал событий", tables=[table])
