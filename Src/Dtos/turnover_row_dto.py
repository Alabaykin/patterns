from dataclasses import dataclass
from math import isfinite

from Src.Core.exception import arguments_exception
from Src.Core.validator import validator
from Src.Models.nomenclature_model import nomenclature_model
from Src.Models.range_model import range_model
from Src.Models.warehouse_model import warehouse_model


@dataclass(init=False)
class turnover_row_dto:
    """Строка количественной оборотно-сальдовой ведомости."""

    _nomenclature: nomenclature_model
    _storage: warehouse_model
    _range: range_model
    _opening_balance: float
    _receipt: float
    _expense: float

    def __init__(self, nomenclature: nomenclature_model, storage: warehouse_model, range: range_model,
                 opening_balance: float = 0.0, receipt: float = 0.0, expense: float = 0.0):
        """Создать строку с проверкой ссылок и начальных показателей."""
        self.nomenclature = nomenclature
        self.storage = storage
        self.range = range
        self.opening_balance = opening_balance
        self.receipt = receipt
        self.expense = expense

    @property
    def nomenclature(self) -> nomenclature_model:
        """Номенклатура строки ведомости."""
        return self._nomenclature

    @nomenclature.setter
    def nomenclature(self, value: nomenclature_model) -> None:
        """Установить ссылку на номенклатуру."""
        validator.validate(value, nomenclature_model)
        self._nomenclature = value

    @property
    def storage(self) -> warehouse_model:
        """Склад строки ведомости."""
        return self._storage

    @storage.setter
    def storage(self, value: warehouse_model) -> None:
        """Установить ссылку на склад."""
        validator.validate(value, warehouse_model)
        self._storage = value

    @property
    def range(self) -> range_model:
        """Единица измерения показателей строки."""
        return self._range

    @range.setter
    def range(self, value: range_model) -> None:
        """Установить ссылку на единицу измерения."""
        validator.validate(value, range_model)
        self._range = value

    @property
    def opening_balance(self) -> float:
        """Остаток до начала периода."""
        return self._opening_balance

    @opening_balance.setter
    def opening_balance(self, value: float) -> None:
        """Установить конечный числовой начальный остаток."""
        self._opening_balance = self._number(value, "opening_balance")

    @property
    def receipt(self) -> float:
        """Приход за период."""
        return self._receipt

    @receipt.setter
    def receipt(self, value: float) -> None:
        """Установить неотрицательный приход."""
        self._receipt = self._number(value, "receipt", non_negative=True)

    @property
    def expense(self) -> float:
        """Расход за период, положительное число."""
        return self._expense

    @expense.setter
    def expense(self, value: float) -> None:
        """Установить неотрицательный расход."""
        self._expense = self._number(value, "expense", non_negative=True)

    @staticmethod
    def _number(value: float, field_name: str, non_negative: bool = False) -> float:
        """Проверить количество до изменения показателя строки."""
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not isfinite(value):
            raise arguments_exception("Ожидается конечное число", field_name)
        if non_negative and value < 0:
            raise arguments_exception("Показатель не может быть отрицательным", field_name)
        return value

    @property
    def closing_balance(self) -> float:
        """Конечный остаток всегда соответствует текущим колонкам строки."""
        return self.opening_balance + self.receipt - self.expense
