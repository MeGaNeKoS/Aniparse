from __future__ import annotations

import re
from collections.abc import Iterator

from aniparse.abstraction.keyword_base import ElementEntry, WordListProvider
from aniparse.abstraction.parser_base import AbstractParser
from aniparse.core import constant
from aniparse.core.numbers import decimal_start
from aniparse.core.rhythm import is_leading_file_index
from aniparse.core.token import Token
from aniparse.core.token_tags import Tag

TITLE_WEIGHT = 1.25
AMBIGUOUS_TITLE_WEIGHT = 0.5
ADJACENT_NUMBER_WEIGHT = 0.75
ATTACHED_PREFIXES = ("EP", "E", "S")
SEASON_EPISODE = re.compile(r"\d+[Ee]\d+")
TitleMatch = tuple[list[Token], ElementEntry, list[Token]]


def attached_sequence_prefix(parser: AbstractParser, index: int) -> str | None:
    tokens = parser.tokens.tokens
    if index + 1 >= len(tokens) or not tokens[index + 1].content.isdecimal():
        return None
    word = tokens[index].content
    if not word.upper().endswith(ATTACHED_PREFIXES):
        return None
    marker = word[-2:] if word.upper().endswith("EP") else word[-1]
    number = tokens[index + 1]
    if word == marker:
        return None
    if marker.upper() == "S" and not SEASON_EPISODE.match(parser.filename, number.index):
        return None
    offset = 1 if is_leading_file_index(parser.tokens, parser.delimiter_profile) else 0
    start = _title_start(tokens, offset)
    if start > index:
        return None
    candidate = parser.filename[tokens[start].index:number.index]
    if not _find_series(parser, candidate[:-len(marker)]):
        return None
    if _find_series(parser, candidate) or _find_series(parser, candidate + number.content):
        return None
    return marker


def match_known_title(parser: AbstractParser, candidates: list[Token]) -> list[Token]:
    start = _title_start(parser.tokens.tokens)
    match = _match_heading(parser, start)
    if not match:
        return candidates
    matched, entry, numbers = match
    if not numbers and candidates and candidates[-1].index > matched[-1].index:
        stop = parser.tokens.get_index(matched[-1]) + 1
        if not _complete_title_boundary(parser.tokens.tokens, stop):
            return candidates
    for number in numbers:
        if Tag.SEQUENCE_NUMBER in number.possibilities:
            number.add_possibility(Tag.SERIES_TITLE, base_score=AMBIGUOUS_TITLE_WEIGHT)
            number.add_possibility(Tag.SEQUENCE_NUMBER, base_score=ADJACENT_NUMBER_WEIGHT)
    return _mark_title(matched, entry)


def _match_heading(parser: AbstractParser, start: int) -> TitleMatch | None:
    tokens = parser.tokens.tokens
    for stop in _heading_ends(tokens, start):
        last = tokens[stop - 1]
        numeric = last.content.isdecimal()
        complete = numeric or _complete_title_boundary(tokens, stop)
        if complete and (match := _catalog_span(parser, start, stop)):
            return *match, []
        if numeric and (episode := _adjacent_episode(parser, start, stop)):
            return episode
    return None


def _heading_ends(tokens: list[Token], start: int) -> Iterator[int]:
    end = _trim_separators(tokens, start, len(tokens))
    if end > start:
        yield end
    for index in range(end - 1, start, -1):
        token = tokens[index]
        if token.bracket_group:
            continue
        marker = token.possibilities.get(Tag.SEQUENCE_PREFIX)
        sequence = marker and marker.descriptor in (Tag.EPISODE, Tag.SEASON)
        dash = token.content in constant.DASHES and _is_separator(tokens[index - 1])
        if not sequence and not dash and token.content not in constant.OPEN_BRACKETS:
            continue
        stop = _trim_separators(tokens, start, index)
        if stop > start:
            yield stop


def _adjacent_episode(parser: AbstractParser, start: int, stop: int) -> TitleMatch | None:
    tokens = parser.tokens.tokens
    stop = _before_release_version(tokens, start, stop)
    for episode_start in _episode_starts(tokens, start, stop):
        boundary = _trim_separators(tokens, start, episode_start)
        if boundary == start or boundary == episode_start:
            continue
        if match := _catalog_span(parser, start, boundary):
            return *match, tokens[episode_start:stop]
    return None


def _catalog_span(parser: AbstractParser, start: int, stop: int) -> tuple[list[Token], ElementEntry] | None:
    tokens = parser.tokens.tokens
    end = tokens[stop - 1].index + len(tokens[stop - 1].content)
    text = parser.filename[tokens[start].index:end]
    trailing_dot = stop < len(tokens) and tokens[stop].content == constant.DOT
    if trailing_dot and (punctuated := _find_series(parser, text + constant.DOT)):
        return tokens[start:stop + 1], punctuated
    if start and tokens[start - 1].content == constant.DOT:
        dotted = _find_series(parser, constant.DOT + text)
        if dotted:
            return tokens[start - 1:stop], dotted
    entry = _find_series(parser, text)
    return (tokens[start:stop], entry) if entry else None


def _before_release_version(tokens: list[Token], start: int, stop: int) -> int:
    if stop - start < 4 or Tag.RELEASE_VERSION not in tokens[stop - 1].possibilities:
        return stop
    if tokens[stop - 2].content.casefold() != "v":
        return stop
    boundary = _trim_separators(tokens, start, stop - 2)
    return boundary if boundary > start and tokens[boundary - 1].content.isdecimal() else stop


def _complete_title_boundary(tokens: list[Token], stop: int) -> bool:
    remainder = (item for item in tokens[stop:] if not _is_separator(item))
    first = next(remainder, None)
    if first is None:
        return True
    prefix = first.possibilities.get(Tag.SEQUENCE_PREFIX)
    if prefix and prefix.descriptor in (Tag.EPISODE, Tag.SEASON):
        number = next(remainder, None)
        return bool(number and number.content.isdecimal())
    if first.content in constant.DASHES:
        next_word = next(remainder, None)
        return bool(next_word and (next_word.content.isdecimal() or Tag.SEQUENCE_PREFIX in next_word.possibilities))
    if first.content in constant.OPEN_BRACKETS:
        return all(item.bracket_group or Tag.BRACKET in item.possibilities for item in remainder)
    return False


def _episode_starts(tokens: list[Token], start: int, stop: int) -> Iterator[int]:
    yield stop - 1
    whole = decimal_start(tokens, stop - 1)
    if start < whole < stop - 1:
        yield whole


def _title_start(tokens: list[Token], offset: int = 0) -> int:
    for index in range(offset, len(tokens)):
        token = tokens[index]
        if index == 0 and token.possibilities.keys() == {Tag.FILE_INDEX}:
            continue
        if not token.bracket_group and token.content not in constant.BRACKETS and not _is_separator(token):
            return index
    return len(tokens)


def _trim_separators(tokens: list[Token], start: int, stop: int) -> int:
    while stop > start and _is_separator(tokens[stop - 1]):
        stop -= 1
    return stop


def _is_separator(token: Token) -> bool:
    return token.content.isspace() or token.content in (constant.DOT, constant.UNDERSCORE)


def _title_variants(text: str) -> Iterator[str]:
    yield text
    spaced = constant.SPACE.join(text.replace(constant.UNDERSCORE, constant.SPACE).split())
    if spaced != text:
        yield spaced
    if constant.DOT not in spaced:
        return
    dotted = re.sub(r"(?<!\d)\.(?=[^.\s])|\.(?=[^.\s\d])", constant.SPACE, spaced)
    if dotted != spaced:
        yield dotted
    plain = re.sub(r"(?<=\d)\.(?=\d)", constant.SPACE, dotted)
    if plain != dotted:
        yield plain


def _find_series(parser: AbstractParser, text: str) -> ElementEntry | None:
    for title in _title_variants(text):
        entry = _lookup(parser, title)
        if entry is not None:
            return entry
    return None


def _lookup(parser: AbstractParser, title: str) -> ElementEntry | None:
    for provider in (parser.title_provider, parser.word_list_manager):
        if provider is None:
            continue
        for entry in provider.find(title, fuzzy=False):
            if Tag.SERIES_TITLE in entry.categories:
                return entry
    return None


def _mark_title(matched: list[Token], entry: ElementEntry) -> list[Token]:
    for part in matched:
        if part is matched[0] or part is matched[-1] or not _is_separator(part):
            part.add_possibility(Tag.SERIES_TITLE, element=entry, base_score=TITLE_WEIGHT)
    return matched


def known_title_text(tokens: list[Token]) -> str | None:
    first = tokens[0].possibilities.get(Tag.TITLE)
    if not first or not first.element or Tag.SERIES_TITLE not in first.element.categories:
        return None
    expected = WordListProvider.normalize(first.element.word)
    raw = "".join(token.content for token in tokens)
    return next((text for text in _title_variants(raw) if WordListProvider.normalize(text) == expected), None)


def is_title_decimal(parser: AbstractParser, left: Token, right: Token) -> bool:
    if left.bracket_group or right.bracket_group:
        return False
    tokens = parser.tokens.tokens
    start = _title_start(tokens)
    if start == len(tokens) or tokens[start].index > left.index:
        return False
    match = _match_heading(parser, start)
    return bool(match and right in match[0])
