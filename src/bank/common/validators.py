from datetime import datetime
from decimal import Decimal

def validate_non_empty_string(value: str, field_name: str) -> str:
    if not isinstance(value, str):
        raise TypeError(f"{field_name} должен быть строкой")

    value = value.strip()

    if not value:
        raise ValueError(f"{field_name} не может быть пустым")

    return value

def validate_time(value: datetime) -> None:
    if not isinstance(value, datetime):
        raise TypeError("время должно быть datetime")
    if value.utcoffset() is None:
        raise ValueError("у времени должен быть указан часовой пояс")

def validate_decimal(value: Decimal) -> None:
    if not isinstance(value, Decimal):
        raise TypeError("значение должно быть Decimal")
    if not value.is_finite() or value < 0:
        raise ValueError("значение должно быть конечным и неотрицательным")
