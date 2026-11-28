import csv
import json
from io import StringIO
from unittest.mock import patch

import pytest

from Src.Core.event_type import event_type
from Src.Core.exception import arguments_exception, operation_exception
from Src.Dtos.filter_dto import filter_dto
from Src.Dtos.log_event_dto import log_event_dto
from Src.Dtos.log_query_dto import log_query_dto
from Src.Dtos.report_type_enum import report_type_enum
from Src.Logics.log_service import log_service
from Src.Logics.observer import observer
from Src.Logics.report_factory import report_factory
from Src.Models.settings_model import settings_model


def read_records(path):
    """Прочитать строки журнала как JSON для проверки фактической записи."""
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def test_logger_writes_dto_and_preserves_existing_records(tmp_path):
    """Подписчик дописывает UTF-8 записи и отклоняет неструктурированные параметры."""
    # Подготовка
    path = tmp_path / "app.log"
    logger = log_service(str(path))
    try:
        # Действие
        observer.create(event_type.crud_operation(), log_event_dto("CREATE", "group/1", "Создана группа"))
        observer.create(event_type.crud_operation(), log_event_dto("DELETE", "group/1", "Удалена группа"))
        with pytest.raises(arguments_exception):
            logger.handler(event_type.crud_operation(), {"operation": "CREATE"})
        records = read_records(path)

        # Проверки
        assert [row["operation"] for row in records] == ["CREATE", "DELETE"]
        assert records[0]["message"] == "Создана группа"
        assert records[0]["timestamp"]
        assert records[0]["status"] == "success"
        assert records[0]["subsystem"] == "CRUD"
        assert records[0]["level"] == "INFO"
    finally:
        observer.delete(logger)


def test_logging_crud_and_warehouse_operations(tmp_path):
    """Реальные CRUD, складские движения и ОСВ доходят через наблюдатель до файла."""
    from main import service, storage

    # Подготовка
    storage.load()
    path = tmp_path / "operations.log"
    logger = log_service(str(path))
    try:
        # Действие
        group = service.create("group", {"name": "Группа для журнала"})
        service.get("group", group.id)
        service.list_entities("group")
        service.update("group", group.id, {"name": "Изменённая группа для журнала"})
        service.delete("group", group.id)
        nom = storage.nomenclatures[0]
        transaction = service.create("transaction", {
            "name": "Движение для журнала", "value": 5, "period": "2026-11-28T12:00:00",
            "storage": {"id": storage.warehouses[0].id},
            "nomenclature": {"id": nom.id}, "range": {"id": nom.range.id},
        })
        service.update("transaction", transaction.id, {
            "name": transaction.name, "value": -2, "period": "2026-11-28T12:00:00",
            "storage": {"id": transaction.storage.id}, "nomenclature": {"id": nom.id},
            "range": {"id": nom.range.id},
        })
        service.turnover(filter_dto())
        service.delete("transaction", transaction.id)
        records = read_records(path)

        # Проверки
        crud = [row for row in records if row["event"] == event_type.crud_operation()]
        assert {"CREATE", "READ", "UPDATE", "DELETE"} <= {row["operation"] for row in crud}
        warehouse = [row for row in records if row["event"] == event_type.storage_operation()]
        assert [row["operation"] for row in warehouse] == ["CREATE", "UPDATE", "TURNOVER", "DELETE"]
        assert "количество=-2" in warehouse[1]["message"]
    finally:
        observer.delete(logger)
        storage.load()


def test_logging_web_responses_processed_by_flask(tmp_path):
    """Flask сообщает об успешном ответе и доменной ошибке, сохраняя их HTTP-коды."""
    from main import app

    # Подготовка
    path = tmp_path / "web.log"
    logger = log_service(str(path))
    try:
        # Действие
        with app.test_client() as client:
            good = client.get("/api/entities/group_model")
            missing = client.get("/api/entities/group_model/missing-log-test")
            invalid = client.post("/api/filter/group_model", json={
                "filters": [{"field_name": "_private", "value": "Мука"}]
            })
        records = [row for row in read_records(path) if row["event"] == event_type.web_request()]

        # Проверки
        assert good.status_code == 200
        assert invalid.status_code == 400
        assert missing.status_code == 404
        # Неверное тело Connexion отклоняет до Flask, поэтому записи POST нет.
        assert [(row["operation"], row["status"]) for row in records] == [
            ("GET", "200"), ("GET", "404")
        ]
        assert [row["level"] for row in records] == ["DEBUG", "ERROR"]
    finally:
        observer.delete(logger)


def test_logging_settings_changes_and_reload(tmp_path):
    """Присваивание и перезагрузка настроек сообщают об изменениях, неверное значение — нет."""
    from main import settings
    from Src.Logics.convert_factory import convert_factory

    # Подготовка
    settings.load()
    path = tmp_path / "settings.log"
    logger = log_service(str(path))
    original = settings.settings.response_format
    changed = report_type_enum.CSV if original is not report_type_enum.CSV else report_type_enum.TXT
    try:
        # Действие
        settings.settings.response_format = changed
        settings.settings.response_format = changed
        settings.settings.organization.name = "Организация для журнала"
        with pytest.raises(arguments_exception):
            settings.settings.organization.inn = "ошибка"
        with pytest.raises(arguments_exception):
            settings.settings.response_format = "UNKNOWN"
        data = convert_factory().serialize(settings.settings)
        data["boss_name"] = "Руководитель для журнала"
        source = tmp_path / "settings.json"
        source.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        settings.load(str(source))
        settings.convert()
        records = read_records(path)

        # Проверки
        changes = [row for row in records if row["event"] == event_type.change_settings()]
        assert len(changes) == 3
        assert changes[0]["target"] == "settings.response_format"
        assert changes[1]["target"] == "settings.organization.name"
        assert "boss_name" in changes[2]["message"]
        assert len([row for row in records if row["event"] == event_type.load_settings()]) == 1
    finally:
        observer.delete(logger)
        settings.load()


def test_logging_file_failure_does_not_interrupt_business_operation(tmp_path):
    """Сбой записи журнала не отменяет уже выполненную доменную операцию."""
    # Подготовка
    logger = log_service(str(tmp_path))
    try:
        # Действие и проверки
        logger.handler(event_type.crud_operation(), log_event_dto("READ", "group", "Получен список"))
    finally:
        observer.delete(logger)


def test_log_service_reads_legacy_and_new_records_with_filters_and_sorting(tmp_path):
    """Записи разных версий читаются вместе. Границы периода включаются в результат."""
    # Подготовка
    path = tmp_path / "app.log"
    legacy = {
        "event": event_type.crud_operation(), "operation": "CREATE", "target": "group/1",
        "status": "success", "message": "Создана группа", "timestamp": "2026-11-28T10:00:00+08:00",
    }
    path.write_text(json.dumps(legacy) + "\n", encoding="utf-8")
    logger = log_service(str(path))
    try:
        logger.handler(event_type.crud_operation(), log_event_dto(
            "UPDATE", "group/1", "Обновлена\u2028группа", timestamp="2026-11-28T02:30:00Z"
        ))
        logger.handler(event_type.crud_operation(), log_event_dto(
            "READ", "group/1", "Получена группа", timestamp="2026-11-28T02:15:00Z"
        ))
        logger.handler(event_type.storage_operation(), log_event_dto(
            "TURNOVER", "transactions", "Сформирована ОСВ", timestamp="2026-11-28T02:20:00Z"
        ))

        # Действие
        result = logger.read(log_query_dto(
            level="INFO", subsystem="CRUD", date_from="2026-11-28T02:00:00Z",
            date_to="2026-11-28T02:30:00Z", order="asc",
        ))
        default_result = logger.read(log_query_dto())

        # Проверки
        assert [record.operation for record in result] == ["CREATE", "UPDATE"]
        assert result[0].timestamp.isoformat() == "2026-11-28T02:00:00+00:00"
        assert result[1].message == "Обновлена\u2028группа"
        assert [record.operation for record in default_result] == ["UPDATE", "TURNOVER", "READ", "CREATE"]
    finally:
        observer.delete(logger)


def test_log_service_reads_empty_journal_and_reports_invalid_record(tmp_path):
    """Отсутствующий журнал пуст. Ошибка чтения записи содержит номер строки."""
    # Подготовка
    path = tmp_path / "app.log"
    logger = log_service(str(path))
    try:
        # Действие
        empty = logger.read(log_query_dto())
        path.write_text("\n{", encoding="utf-8")

        # Проверки
        assert empty == []
        with pytest.raises(operation_exception, match="в строке 2"):
            logger.read(log_query_dto())
    finally:
        observer.delete(logger)


def test_api_reads_logs_in_json_and_validates_query(tmp_path):
    """Метод Swagger возвращает выбранные записи и отклоняет неверные параметры."""
    from main import app, logger

    # Подготовка
    path = tmp_path / "api.log"
    with patch.object(logger, "_log_service__file_name", path):
        logger.handler(event_type.crud_operation(), log_event_dto(
            "UPDATE", "group/2", "Обновлена группа", timestamp="2026-11-28T02:00:00Z"
        ))
        logger.handler(event_type.storage_operation(), log_event_dto("TURNOVER", "transactions", "Сформирована ОСВ"))
        logger.handler(event_type.crud_operation(), log_event_dto(
            "CREATE", "group/1", "Создана группа", timestamp="2026-11-28T03:00:00Z"
        ))

        # Действие
        with app.test_client() as client:
            response = client.get("/api/logs?level=INFO&subsystem=CRUD&sort_by=operation&order=desc")
            period = client.get("/api/logs?subsystem=CRUD&date_from=2026-11-28T10%3A30%3A00%2B08%3A00")
            invalid_level = client.get("/api/logs?level=UNKNOWN")
            invalid_sort = client.get("/api/logs?sort_by=_timestamp")
            invalid_period = client.get("/api/logs?date_from=2026-11-29T00:00:00Z&date_to=2026-11-28T00:00:00Z")

        # Проверки
        assert response.status_code == 200
        records = response.json()
        assert [record["operation"] for record in records] == ["UPDATE", "CREATE"]
        assert all(record["subsystem"] == "CRUD" and record["level"] == "INFO" for record in records)
        assert period.status_code == 200
        assert [record["operation"] for record in period.json()] == ["CREATE"]
        assert invalid_level.status_code == 400
        assert invalid_sort.status_code == 400
        assert invalid_period.status_code == 400


def test_log_report_csv_preserves_cells_and_escapes_excel_formulas():
    """Табличный отчёт даёт четыре колонки и не превращает сообщение в формулу."""
    # Подготовка
    record = log_event_dto(
        "UPDATE", "group/1", '=1+1; "значение"\nвторая строка',
        timestamp="2026-11-28T02:00:00Z", event=event_type.crud_operation(),
    )
    report = report_factory(settings_model()).create(report_type_enum.CSV, flat_csv=True)

    # Действие
    result = report.build(log_service.report_data([record]))
    text = bytes(result.binary).decode("utf-8-sig")
    rows = list(csv.reader(StringIO(text, newline=""), delimiter=";"))

    # Проверки
    assert bytes(result.binary).startswith(b"\xef\xbb\xbf")
    assert rows == [
        ["Период", "Название подсистемы", "Тип сообщения", "Сообщение"],
        ["2026-11-28T02:00:00+00:00", "CRUD", "INFO", '\'=1+1; "значение"\nвторая строка'],
    ]


def test_api_exports_logs_to_files_and_inline_markdown(tmp_path):
    """Swagger отдаёт TXT и CSV как файлы, а Markdown как текст с тем же отбором."""
    from main import app, logger

    # Подготовка
    path = tmp_path / "export.log"
    with patch.object(logger, "_log_service__file_name", path):
        logger.handler(event_type.crud_operation(), log_event_dto(
            "UPDATE", "group/1", "Обновлена | группа", timestamp="2026-11-28T02:00:00Z"
        ))
        logger.handler(event_type.storage_operation(), log_event_dto("TURNOVER", "transactions", "Сформирована ОСВ"))
        logger.handler(event_type.crud_operation(), log_event_dto(
            "CREATE", "group/2", "Создана группа", timestamp="2026-11-28T03:00:00Z"
        ))
        query = "?subsystem=CRUD&level=INFO&sort_by=timestamp&order=asc"

        # Действие
        with app.test_client() as client:
            txt = client.get("/api/logs/export/TXT" + query)
            csv_file = client.get("/api/logs/export/CSV" + query)
            markdown = client.get("/api/logs/export/MARKDOWN" + query)
            empty = client.get("/api/logs/export/CSV?subsystem=NONE")
            invalid = client.get("/api/logs/export/XML")

        # Проверки
        assert txt.status_code == csv_file.status_code == markdown.status_code == empty.status_code == 200
        assert invalid.status_code == 400
        assert 'attachment; filename="logs.txt"' in txt.headers["Content-Disposition"]
        assert 'attachment; filename="logs.csv"' in csv_file.headers["Content-Disposition"]
        assert "Content-Disposition" not in markdown.headers
        assert txt.headers["Content-Type"].startswith("text/plain")
        assert csv_file.headers["Content-Type"].startswith("text/csv")
        assert markdown.headers["Content-Type"].startswith("text/plain")
        assert "Обновлена \\| группа" in markdown.text
        for response in (txt, csv_file, markdown):
            assert "Сформирована ОСВ" not in response.text
            assert response.text.index("Обновлена") < response.text.index("Создана")
        assert empty.content.decode("utf-8-sig").splitlines() == [
            "Период;Название подсистемы;Тип сообщения;Сообщение"
        ]
