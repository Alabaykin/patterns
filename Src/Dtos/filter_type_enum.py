from enum import Enum


class filter_type_enum(Enum):
    """Варианты сравнения строк при фильтрации."""

    EQUALS = "EQUALS"
    LIKE = "LIKE"
    LESS_THAN = "LESS_THAN"
    LESS_EQUALS = "LESS_EQUALS"
    GREATER_THAN = "GREATER_THAN"
    GREATER_EQUALS = "GREATER_EQUALS"
