import pytest

from Src.Core.abstract_abservable import abstract_abservable
from Src.Core.event_type import event_type
from Src.Core.exception import arguments_exception, operation_exception
from Src.Logics.observer import observer
from Src.Logics.settings_manager import settings_manager


class recording_handler(abstract_abservable):
    """Подписчик, сохраняющий полученные сообщения для проверки."""

    def __init__(self):
        self.events = []

    def handler(self, event_types: str, params: object = None) -> None:
        self.events.append((event_types, params))


def test_observer_subscription_and_delete():
    """Повторная подписка не дублирует сообщения, отписка прекращает доставку."""
    # Подготовка
    saved = observer.handlers.copy()
    observer.handlers.clear()
    source = recording_handler()
    params = {"name": "Настройки"}
    try:
        # Действие
        observer.add(source)
        observer.add(source)
        observer.create(event_type.change_settings(), params)
        observer.delete(source)
        observer.delete(source)
        observer.create(event_type.load_settings())

        # Проверки
        assert source.events == [(event_type.change_settings(), params)]
        assert source.events[0][1] is params
        assert observer.handlers == []
        with pytest.raises(arguments_exception):
            observer.add(object())
    finally:
        observer.handlers[:] = saved


def test_observer_unsubscribe_during_notification():
    """Отписка внутри обработчика не пропускает следующего получателя сообщения."""
    # Подготовка
    class once_handler(recording_handler):
        def handler(self, event_types: str, params: object = None) -> None:
            super().handler(event_types, params)
            observer.delete(self)

    saved = observer.handlers.copy()
    observer.handlers.clear()
    first = once_handler()
    second = recording_handler()
    try:
        observer.add(first)
        observer.add(second)

        # Действие
        observer.create(event_type.load_settings())
        observer.create(event_type.change_settings())

        # Проверки
        assert first.events == [(event_type.load_settings(), None)]
        assert second.events == [(event_type.load_settings(), None), (event_type.change_settings(), None)]
    finally:
        observer.handlers[:] = saved


def test_settings_manager_observer_events(tmp_path):
    """Менеджер сообщает об успешной загрузке и конвертации, но не об ошибке чтения."""
    # Подготовка
    saved = observer.handlers.copy()
    observer.handlers.clear()
    source = recording_handler()
    observer.add(source)
    try:
        manager = settings_manager()
        same = settings_manager()

        # Действие
        manager.load()
        settings = manager.settings
        assert manager.convert()
        with pytest.raises(operation_exception):
            manager.load(str(tmp_path / "missing.json"))

        # Проверки
        assert manager is same
        assert manager.settings is settings
        assert observer.handlers.count(manager) == 1
        assert source.events == [(event_type.load_settings(), None), (event_type.change_settings(), None)]
    finally:
        observer.handlers[:] = saved
