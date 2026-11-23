from dataclasses import dataclass


@dataclass(frozen=True, order=True)
class turnover_key_dto:
    """Измерения строки ОСВ для упорядоченной группировки операций."""

    storage_id: str
    nomenclature_id: str
    range_id: str

    @classmethod
    def from_transaction(cls, transaction) -> "turnover_key_dto":
        return cls(transaction.storage.id, transaction.nomenclature.id, transaction.range.id)
