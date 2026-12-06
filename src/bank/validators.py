def validate_non_empty_string(value: str, field_name: str) -> str:
    if not isinstance(value, str):
        raise TypeError(f"{field_name} должен быть строкой")

    value = value.strip()

    if not value:
        raise ValueError(f"{field_name} не может быть пустым")

    return value