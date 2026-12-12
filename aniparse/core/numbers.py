from math import isfinite


def parse_integer(text: str) -> int | None:
    if not text.isdecimal():
        return None
    try:
        return int(text)
    except ValueError:
        return None


def parse_decimal(text: str) -> float | None:
    whole, _, fraction = text.partition(".")
    if not whole.isdecimal() or not fraction.isdecimal():
        return None
    value = float(text)
    return value if isfinite(value) else None
