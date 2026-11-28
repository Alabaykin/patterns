from flask import jsonify

from Src.Core.exception import arguments_exception, operation_exception
from Src.Core.validator import validator
from Src.Dtos.log_query_dto import log_query_dto
from Src.Dtos.report_type_enum import report_type_enum
from Src.Logics.convert_factory import convert_factory
from Src.Logics.deserialize_factory import deserialize_factory
from Src.Logics.log_service import log_service
from Src.Logics.report_factory import report_factory


class log_controller:
    """HTTP-адаптер для чтения журнала."""

    def __init__(self, service: log_service, reports: report_factory):
        validator.validate(service, log_service)
        validator.validate(reports, report_factory)
        self.__service = service
        self.__reports = reports

    def get_logs(self, **parameters):
        """Преобразовать параметры запроса в DTO и вернуть записи журнала."""
        return self._respond(parameters)

    def export_logs(self, format_name: str, **parameters):
        """Сформировать журнал в выбранном формате через фабрику отчётов."""
        validator.validate(format_name, str)
        report_type = report_type_enum.__members__.get(format_name.upper())
        if report_type not in (report_type_enum.TXT, report_type_enum.CSV, report_type_enum.MARKDOWN):
            raise arguments_exception("Доступны форматы TXT, CSV и MARKDOWN", "format_name")
        return self._respond(parameters, report_type)

    def _respond(self, parameters: dict, report_type: report_type_enum | None = None):
        """Прочитать отобранные записи для JSON или отчёта."""
        query = deserialize_factory().deserialize_as(log_query_dto, parameters)
        try:
            records = self.__service.read(query)
        except operation_exception as error:
            return jsonify(detail=error.message), 500
        if report_type is None:
            return jsonify(convert_factory().serialize(records))

        report = self.__reports.create(report_type, flat_csv=True)
        result = report.build(self.__service.report_data(records))
        inline = report_type is report_type_enum.MARKDOWN
        response = report.create_response(result, "logs", as_attachment=not inline)
        if inline:
            response.mimetype = "text/plain"
        return response
