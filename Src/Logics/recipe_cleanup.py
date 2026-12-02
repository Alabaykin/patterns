from dataclasses import dataclass, field

from Src.Core.abstract_abservable import abstract_abservable
from Src.Core.abstract_entity import abstract_entity
from Src.Core.event_type import event_type
from Src.Core.exception import arguments_exception
from Src.Models.nomenclature_model import nomenclature_model
from Src.Models.recipe_model import recipe_model


@dataclass
class nomenclature_deletion:
    """Прямые ссылки и предложенные подписчиком замены для одного удаления."""

    ingredient: nomenclature_model
    owners: list[abstract_entity]
    replacements: dict[str, recipe_model] = field(default_factory=dict)


class recipe_cleanup(abstract_abservable):
    """Подписчик готовит новые составы, пока сервис проверяет возможность удаления."""

    def handler(self, event_types: str, params: object = None) -> None:
        if event_types != event_type.deleting_nomenclature():
            return
        if not isinstance(params, nomenclature_deletion):
            raise arguments_exception("Ожидаются данные удаления номенклатуры", "params")
        for owner in params.owners:
            if isinstance(owner, recipe_model) and owner.target_nomenclature != params.ingredient:
                params.replacements[owner.id] = owner.without_ingredient(params.ingredient)
