
"""
Типы сообщений
"""
class event_type:

    @staticmethod
    def deleting_nomenclature() -> str:
        """Подготовить связанные рецепты к удалению ингредиента."""
        return "deleting_nomenclature"

    @staticmethod
    def recipe_cleanup() -> str:
        """Выполнена очистка состава рецепта при удалении номенклатуры."""
        return "recipe_cleanup"

    @staticmethod
    def crud_operation() -> str:
        """Выполнена CRUD операция над доменной сущностью."""
        return "crud_operation"

    @staticmethod
    def storage_operation() -> str:
        """Выполнена складская операция или сформирована ОСВ."""
        return "storage_operation"

    @staticmethod
    def web_request() -> str:
        """Завершён вызов Web-метода."""
        return "web_request"

    """
    Изменены настройки
    """
    @staticmethod
    def change_settings() -> str:
        return "change_settings"

    """
    Загружены настройки
    """
    @staticmethod
    def load_settings() -> str:
        return "load_settings"
