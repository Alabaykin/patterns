from Src.Core.abstract_abservable import abstract_abservable
from Src.Core.event_type import event_type
from Src.Core.validator import validator
from Src.Dtos.log_event_dto import log_event_dto
from Src.Dtos.nomenclature_deletion_dto import nomenclature_deletion_dto
from Src.Models.recipe_model import recipe_model


class recipe_cleanup(abstract_abservable):
    """Наблюдатель, очищающий состав рецептов при удалении номенклатуры и готовящий запись журнала."""

    def __eq__(self, other: object) -> bool:
        """Считать экземпляры одного типа равными, чтобы исключить повторную подписку."""
        return type(self) is type(other)

    def handler(self, event_types: str, params: object = None) -> None:
        """Обработать событие удаления номенклатуры и подготовить обновлённые составы рецептов."""
        validator.validate(event_types, str)
        if event_types != event_type.deleting_nomenclature():
            return
        validator.validate(params, nomenclature_deletion_dto)

        ingredient = params.ingredient
        for owner in params.owners:
            if not isinstance(owner, recipe_model) or owner.target_nomenclature == ingredient:
                continue
            replacement = owner.without_ingredient(ingredient)
            removed = len(owner.rows) - len(replacement.rows)
            message = (
                f"Из состава рецепта '{owner.name}' удалена номенклатура "
                f"'{ingredient.name}' ({ingredient.id}), удалено строк: {removed}"
            )
            log_event = log_event_dto("CLEANUP", f"{type(owner).__name__}/{owner.id}", message)
            params.add_replacement(owner, replacement, log_event)
