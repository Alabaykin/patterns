from Src.Core.event_type import event_type
from Src.Dtos.log_event_dto import log_event_dto
from Src.Logics.observer import observer
from itertools import groupby

from Src.Core.exception import arguments_exception
from Src.Dtos.filter_dto import filter_dto
from Src.Dtos.filter_item_dto import filter_item_dto
from Src.Dtos.filter_type_enum import filter_type_enum
from Src.Dtos.turnover_key_dto import turnover_key_dto
from Src.Dtos.turnover_row_dto import turnover_row_dto
from Src.Logics.prototype import prototype
from Src.Logics.storage_manager import storage_manager


class turnover_service:
    """Сервис ОСВ: прототип отбирает операции, DTO накапливают показатели."""

    def __init__(self, storage: storage_manager):
        self.__storage = storage

    def build(self, filter: filter_dto) -> list[turnover_row_dto]:
        """Раздельно отобрать начальный остаток и обороты периода из исходной выборки."""
        if not isinstance(filter, filter_dto):
            raise arguments_exception("Ожидается DTO фильтрации", "filter")
        filter.validate()
        with self.__storage.lock:
            source = prototype(self.__storage.transactions)
            selected = source.clone(filter_dto(filter.filters.copy(), filter.recursive))
            before = []
            if filter.date_from is not None:
                before = selected.clone(filter_dto([
                    filter_item_dto("period", filter_type_enum.LESS_THAN, filter.date_from, "transaction_model")
                ], recursive=False)).data
            period = []
            if filter.date_from is not None:
                period.append(filter_item_dto("period", filter_type_enum.GREATER_EQUALS, filter.date_from, "transaction_model"))
            if filter.date_to is not None:
                period.append(filter_item_dto("period", filter_type_enum.LESS_EQUALS, filter.date_to, "transaction_model"))
            movements = selected.clone(filter_dto(period, recursive=False)).data
            rows = self._rows(before, movements)
            observer.create(event_type.storage_operation(), log_event_dto("TURNOVER", "transactions", f"Сформирована ОСВ: {len(rows)} строк"))
            return rows

    @staticmethod
    def _rows(before: list, movements: list) -> list[turnover_row_dto]:
        """Сгруппировать записи по DTO измерений; накапливать показатели в строках DTO."""
        key = turnover_key_dto.from_transaction
        opening_ids = {id(item) for item in before}
        ordered = sorted(before + movements, key=key)
        rows = []
        for _, transactions in groupby(ordered, key=key):
            transactions = list(transactions)
            first = transactions[0]
            row = turnover_row_dto(first.nomenclature, first.storage, first.range)
            for transaction in transactions:
                if id(transaction) in opening_ids:
                    row.opening_balance += transaction.value
                elif transaction.value > 0:
                    row.receipt += transaction.value
                else:
                    row.expense -= transaction.value
            rows.append(row)
        return rows
