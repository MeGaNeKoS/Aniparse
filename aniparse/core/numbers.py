from math import isfinite

from aniparse.core.constant import BASE_METADATA_LABELS, DASHES, DOT, SPACE, UNDERSCORE
from aniparse.core.token import Token
from aniparse.core.token_tags import Tag

NUMBERED_EPISODE_TYPES = frozenset({"OVA", "OAV", "OAD", "ONA", "SP"})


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


def is_episode_anchor(token: Token) -> bool:
    if Tag.SEQUENCE_NUMBER not in token.possibilities:
        return False
    media = (Tag.AUDIO_TERM, Tag.VIDEO_TERM, Tag.VIDEO_RESOLUTION)
    return not any(token.get_score(label) > 0 for label in media)


def typed_episode_end(tokens: list[Token], marker: int, start: int) -> Token | None:
    series_type = tokens[marker]
    if series_type.content.upper() not in NUMBERED_EPISODE_TYPES:
        return None
    if marker and tokens[marker - 1].content[-1:].isalnum():
        return None
    number = tokens[start]
    if not number.content.isdecimal() or not is_episode_anchor(number):
        return None
    if number.possibilities.keys() & (BASE_METADATA_LABELS | {Tag.YEAR, Tag.SERIES_YEAR}):
        return None
    end = start
    fraction = start + 2
    if fraction < len(tokens) and tokens[start + 1].content == DOT and tokens[fraction].content.isdecimal():
        if decimal_start(tokens, fraction) != start or decimal_start(tokens, fraction + 2) == fraction:
            return None
        end = fraction
    elif series_type.index + len(series_type.content) != number.index or not parse_integer(number.content):
        return None

    endpoint = tokens[end]
    if end + 1 == len(tokens):
        return endpoint
    following = tokens[end + 1]
    if following.index != endpoint.index + len(endpoint.content) or not following.content.isalpha():
        return endpoint
    if following.content.casefold() == "v" and end + 2 < len(tokens):
        version = tokens[end + 2]
        if version.index == following.index + 1 and Tag.RELEASE_VERSION in version.possibilities:
            return endpoint
    return None


def is_numbered_bracket(inside: list[Token]) -> bool:
    labels = {
        Tag.SEQUENCE_NUMBER, Tag.SEQUENCE_PREFIX, Tag.SEQUENCE_RANGE, Tag.FILE_INDEX,
        Tag.RELEASE_VERSION, Tag.SEQUENCE_PART, Tag.DELIMITER, Tag.CONTEXT_DELIMITER,
        Tag.CONTEXT_DEPENDENT,
    }
    if not any(item.content.isdecimal() and Tag.SEQUENCE_NUMBER in item.possibilities for item in inside):
        return False
    return all(item.possibilities and item.possibilities.keys() <= labels for item in inside)


def precedes_episode_title(tokens: list[Token], close: int) -> bool:
    if close < 2 or close + 4 >= len(tokens):
        return False
    bracket = tokens[close - 1].bracket_group
    if not bracket or bracket.starts_filename or bracket.close_pos != close:
        return False
    spacing = (SPACE, DOT, UNDERSCORE)
    if tokens[close + 1].content not in spacing or tokens[close + 3].content not in spacing:
        return False
    return tokens[close + 2].content in DASHES and is_numbered_bracket(tokens[bracket.open_pos + 1:close])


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
