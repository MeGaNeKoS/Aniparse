from math import isfinite

from aniparse.core.constant import BASE_METADATA_LABELS, DASHES, DOT
from aniparse.core.token import Token
from aniparse.core.token_tags import Tag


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


def episode_fraction(previous: Token, tokens: list[Token], index: int) -> float | None:
    if index < 2 or tokens[index - 2] is not previous:
        return None
    separator = tokens[index - 1]
    if separator.category != Tag.DELIMITER or separator.content != DOT:
        return None
    return parse_decimal(previous.content + DOT + tokens[index].content)


def matches_range_symbol(text: str, choices: set[str]) -> bool:
    if text in choices:
        return True
    if text in DASHES:
        return "-" in choices
    if text in ("～", "〜"):
        return "~" in choices
    if not text.isalpha():
        return False
    word = text.casefold()
    return any(word == choice.casefold() for choice in choices)


def decimal_start(tokens: list[Token], end: int) -> int:
    if end < 2 or end >= len(tokens):
        return end
    whole, point, fraction = tokens[end - 2:end + 1]
    if point.content != DOT or Tag.DELIMITER not in point.possibilities:
        return end
    for number in (whole, fraction):
        if not number.content.isdecimal() or Tag.SEQUENCE_NUMBER not in number.possibilities:
            return end
        if number.possibilities.keys() & BASE_METADATA_LABELS:
            return end
    return end - 2
