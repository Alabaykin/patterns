import csv
from io import StringIO

from Src.Core.exception import arguments_exception
from Src.Dtos.report_data_dto import report_data_dto
from Src.Logics.table_report import table_report


class csv_report(table_report):
    """CSV для отчётов с несколькими табличными частями или с одной таблицей."""

    def __init__(self, flat: bool = False):
        self.__flat = flat

    @property
    def mimetype(self) -> str:
        """MIME-тип CSV."""
        return "text/csv"

    @property
    def file_extension(self) -> str:
        """Расширение CSV-файла."""
        return "csv"

    @property
    def is_attachment(self) -> bool:
        """CSV отдаётся скачиваемым файлом."""
        return True

    def _render(self, data: report_data_dto) -> str:
        """Записать все значения стандартным CSV writer с экранированием."""
        output = StringIO(newline="")
        writer = csv.writer(output, delimiter=";", lineterminator="\r\n")
        if self.__flat:
            if data.fields or len(data.tables) != 1:
                raise arguments_exception("Для плоского CSV нужна одна таблица", "data")
            table = data.tables[0]
            writer.writerow(table.columns)
            for row in table.rows:
                writer.writerow(self._excel_text(value) for value in row)
            return "\ufeff" + output.getvalue()

        writer.writerow(["section", "row", "field", "value"])
        for field in data.fields:
            writer.writerow(["header", "", field.name, field.value])
        for table in data.tables:
            if not table.rows:
                writer.writerow([table.name, "", "", ""])
            for index, row in enumerate(table.rows, start=1):
                for name, value in zip(table.columns, row):
                    writer.writerow([table.name, index, name, value])
        return output.getvalue()

    @staticmethod
    def _excel_text(value: str) -> str:
        """Сохранить значение журнала как текст, если Excel может принять его за формулу."""
        if value.lstrip().startswith(("=", "+", "-", "@")) or value.startswith(("\t", "\r", "\n")):
            return "'" + value
        return value
