import json

import pytest

from Src.Core.event_type import event_type
from Src.Core.exception import arguments_exception
from Src.Dtos.filter_dto import filter_dto
from Src.Dtos.log_event_dto import log_event_dto
from Src.Dtos.report_type_enum import report_type_enum
from Src.Logics.log_service import log_service
from Src.Logics.observer import observer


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
