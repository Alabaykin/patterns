import pytest

from Src.Core.event_type import event_type
from Src.Core.exception import arguments_exception
from Src.Dtos.log_event_dto import log_event_dto
from Src.Dtos.nomenclature_deletion_dto import nomenclature_deletion_dto
from Src.Logics.observer import observer
from Src.Logics.recipe_cleanup import recipe_cleanup
from Src.Models.group_model import group_model
from Src.Models.nomenclature_model import nomenclature_model
from Src.Models.range_model import range_model
from Src.Models.recipe_model import recipe_model
from Src.Models.recipe_row_model import recipe_row_model


def test_success_nomenclature_deletion_dto_stores_validated_data():
    """DTO проверяет аргументы, хранит замены и проверяет полноту разрешения ссылок."""
    # Подготовка
    unit = range_model.create_kilogramm().base_range
    sugar = nomenclature_model.create_sugar()
    flour = nomenclature_model.create_flour()
    recipe = recipe_model("Тесто", rows=[
        recipe_row_model(sugar, unit, gross=50, net=50),
        recipe_row_model(flour, unit, gross=100, net=100),
    ])
    replacement = recipe.without_ingredient(sugar)
    event = log_event_dto("CLEANUP", f"recipe_model/{recipe.id}", "Очищен рецепт")

    # Действие
    dto = nomenclature_deletion_dto(sugar, [recipe])
    dto.add_replacement(recipe, replacement, event)

    # Проверки
    assert dto.ingredient is sugar
    assert dto.owners == [recipe]
    assert dto.replacements == {recipe.id: replacement}
    assert dto.log_events == [event]
    assert dto.is_fully_resolved({recipe.id}) is True
    assert dto.is_fully_resolved({recipe.id, "other"}) is False


def test_fail_nomenclature_deletion_dto_rejects_invalid_arguments():
    """DTO отклоняет некорректные типы номенклатуры, владельцев и замен."""
    # Подготовка
    group = group_model.create_raw()
    sugar = nomenclature_model.create_sugar()
    recipe = recipe_model("Тесто")
    event = log_event_dto("CLEANUP", f"recipe_model/{recipe.id}", "Очищен рецепт")

    # Действие и проверки
    with pytest.raises(arguments_exception):
        nomenclature_deletion_dto("не модель", [])
    with pytest.raises(arguments_exception):
        nomenclature_deletion_dto(sugar, ["не сущность"])

    dto = nomenclature_deletion_dto(sugar, [recipe])
    with pytest.raises(arguments_exception):
        dto.add_replacement(recipe, group, event)
    with pytest.raises(arguments_exception):
        dto.add_replacement(recipe, recipe, {"operation": "CLEANUP"})


def test_success_recipe_cleanup_prepares_replacements_and_logs():
    """Наблюдатель удаляет все строки с номенклатурой, пропускает выходной продукт и готовит лог."""
    # Подготовка
    group = group_model.create_raw()
    unit = range_model.create_kilogramm().base_range
    sugar = nomenclature_model.create_sugar()
    flour = nomenclature_model.create_flour()
    dough = recipe_model("Тесто", rows=[
        recipe_row_model(sugar, unit, gross=50, net=50),
        recipe_row_model(sugar, unit, gross=25, net=25),
        recipe_row_model(flour, unit, gross=100, net=100),
    ])
    output_recipe = recipe_model(
        "Сахарная пудра",
        rows=[recipe_row_model(flour, unit, gross=10, net=10)],
        target_nomenclature=sugar,
    )
    dto = nomenclature_deletion_dto(sugar, [dough, output_recipe, group])
    cleaner = recipe_cleanup()

    # Действие
    cleaner.handler(event_type.deleting_nomenclature(), dto)

    # Проверки
    assert list(dto.replacements.keys()) == [dough.id]
    cleaned = dto.replacements[dough.id]
    assert len(cleaned.rows) == 1
    assert cleaned.rows[0].nomenclature is flour
    assert len(dto.log_events) == 1
    assert dto.log_events[0].operation == "CLEANUP"
    assert sugar.id in dto.log_events[0].message
    assert "удалено строк: 2" in dto.log_events[0].message


def test_success_recipe_cleanup_ignores_other_events_and_validates_params():
    """Наблюдатель игнорирует чужие события и отклоняет неверные параметры для своего события."""
    # Подготовка
    cleaner = recipe_cleanup()

    # Действие и проверки
    cleaner.handler(event_type.crud_operation(), {"ignored": True})
    with pytest.raises(arguments_exception):
        cleaner.handler(event_type.deleting_nomenclature(), {"invalid": True})


def test_success_recipe_cleanup_avoids_duplicate_registration():
    """Повторная подписка нового экземпляра recipe_cleanup не создаёт дубликатов в observer."""
    # Подготовка
    first = recipe_cleanup()
    second = recipe_cleanup()
    before_count = sum(1 for item in observer.handlers if isinstance(item, recipe_cleanup))

    try:
        # Действие
        observer.add(first)
        observer.add(second)
        after_count = sum(1 for item in observer.handlers if isinstance(item, recipe_cleanup))

        # Проверки
        assert first == second
        assert after_count == max(before_count, 1)
    finally:
        if before_count == 0:
            observer.delete(first)


def test_fail_recipe_without_ingredient_rejects_invalid_type():
    """Метод recipe_model.without_ingredient проверяет тип аргумента через validator."""
    # Подготовка
    recipe = recipe_model("Тесто")

    # Действие и проверки
    with pytest.raises(arguments_exception):
        recipe.without_ingredient("не номенклатура")
