"""JSON key conversion helpers."""


def snake_to_camel(value: str) -> str:
    """Convert a snake_case token to camelCase."""
    if not value or "_" not in value:
        return value
    if value == "non_field_errors":
        return "nonFieldErrors"
    parts = value.split("_")
    return parts[0] + "".join(part.capitalize() for part in parts[1:] if part)


def snake_to_camel_path(path: str) -> str | None:
    """Convert dotted/indexed snake_case field paths to camelCase."""
    if not path:
        return None
    converted = []
    for part in str(path).split("."):
        if part.isdigit():
            converted.append(part)
        else:
            converted.append(snake_to_camel(part))
    return ".".join(converted)
