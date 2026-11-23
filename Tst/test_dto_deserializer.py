import pytest

from Src.Core.exception import arguments_exception
from Src.Dtos.filter_dto import filter_dto
from Src.Dtos.filter_item_dto import filter_item_dto
from Src.Dtos.filter_type_enum import filter_type_enum
from Src.Dtos.turnover_row_dto import turnover_row_dto
from Src.Logics.convert_factory import convert_factory
from Src.Logics.deserialize_factory import deserialize_factory
from Src.Logics.storage_manager import storage_manager


def test_success_deserialize_filter_and_nested_items():
    """Общая фабрика восстанавливает DTO, вложенные условия, операцию и границы периода."""
    # Подготовка
    data = {
        "filters": [{"field_name": "coefficient", "filter_type": "GREATER_EQUALS", "value": 1000,
                     "model_type": "range_model"}],
        "date_from": "2026-11-01T08:00:00+08:00",
    }
    factory = deserialize_factory()

    # Действие
    result = factory.deserialize_as(filter_dto, data)
    restored = factory.deserialize_as(filter_dto, convert_factory().serialize(result))

    # Проверки
    assert isinstance(result.filters[0], filter_item_dto)
    assert result.filters[0].filter_type is filter_type_enum.GREATER_EQUALS
    assert result.filters[0].value == 1000
    assert result.date_from.isoformat() == "2026-11-01T00:00:00+00:00"
    assert restored == result
    assert "type" not in data
    assert "type" not in data["filters"][0]


def test_raise_dto_deserializer_unknown_fields_and_type():
    """Общий механизм отклоняет неизвестные поля и подмену типа вложенного DTO."""
    # Подготовка
    factory = deserialize_factory()
    cases = [
        {"extra": 1},
        {"filters": [{"field_name": "name", "value": "Мука", "extra": 1}]},
        {"filters": [{"type": "Src.Models.group_model.group_model", "field_name": "name", "value": "Мука"}]},
        {"filters": [{"field_name": "name", "value": "Мука", "model_type": 1}]},
    ]
    for data in cases:
        # Действие и проверки
        with pytest.raises(arguments_exception):
            factory.deserialize_as(filter_dto, data)


def test_success_deserialize_turnover_row_and_check_calculated_balance():
    """Результат ОСВ проходит общий механизм с сохранением ссылок и проверкой вычисляемого остатка."""
    # Подготовка
    storage = storage_manager()
    storage.load()
    item = storage.nomenclatures[0]
    row = turnover_row_dto(item, storage.warehouses[0], item.range, 10, 5, 3)
    data = convert_factory().serialize(row)
    factory = deserialize_factory(storage.by_id)

    # Действие
    restored = factory.deserialize_as(turnover_row_dto, data)

    # Проверки
    assert restored.closing_balance == 12
    assert restored.nomenclature is item
    assert restored.storage is row.storage
    data["closing_balance"] = 100
    with pytest.raises(arguments_exception):
        factory.deserialize_as(turnover_row_dto, data)
