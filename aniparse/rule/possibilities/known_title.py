from __future__ import annotations

import re
from typing import Iterator

from aniparse.abstraction.keyword_base import ElementEntry, WordListProvider
from aniparse.abstraction.parser_base import AbstractParser
from aniparse.core import constant
from aniparse.core.numbers import decimal_start
from aniparse.core.token import Token
from aniparse.core.token_tags import Tag

TITLE_WEIGHT = 1.25
AMBIGUOUS_TITLE_WEIGHT = 0.5
ADJACENT_NUMBER_WEIGHT = 0.75


def match_known_title(parser: AbstractParser, candidates: list[Token]) -> list[Token]:
    tokens = parser.tokens.tokens
    start = _title_start(tokens)
    stop = _title_end(tokens, start)
    if stop <= start:
        return candidates

    last = tokens[stop - 1]
    if Tag.SEQUENCE_NUMBER not in last.possibilities or not last.content.isdecimal():
        return candidates
    end = last.index + len(last.content)
    entry = _find_series(parser, parser.filename[tokens[start].index:end])
    if entry:
        return _mark_title(tokens[start:stop], entry)

    for episode_start in _episode_starts(tokens, start, stop):
        boundary = _trim_separators(tokens, start, episode_start)
        if boundary == start or boundary == episode_start:
            continue
        entry = _find_series(parser, parser.filename[tokens[start].index:tokens[boundary].index])
        if entry is None:
            continue
        for number in tokens[episode_start:stop]:
            if Tag.SEQUENCE_NUMBER in number.possibilities:
                number.add_possibility(Tag.SERIES_TITLE, base_score=AMBIGUOUS_TITLE_WEIGHT)
                number.add_possibility(Tag.SEQUENCE_NUMBER, base_score=ADJACENT_NUMBER_WEIGHT)
        return _mark_title(tokens[start:boundary], entry)
    return candidates


def _episode_starts(tokens: list[Token], start: int, stop: int) -> Iterator[int]:
    yield stop - 1
    whole = decimal_start(tokens, stop - 1)
    if start < whole < stop - 1:
        yield whole


def _title_start(tokens: list[Token]) -> int:
    for index, token in enumerate(tokens):
        if index == 0 and token.possibilities.keys() == {Tag.FILE_INDEX}:
            continue
        if not token.bracket_group and Tag.BRACKET not in token.possibilities and not _is_separator(token):
            return index
    return len(tokens)


def _title_end(tokens: list[Token], start: int) -> int:
    for index in range(start + 1, len(tokens)):
        token = tokens[index]
        if token.bracket_group or Tag.BRACKET in token.possibilities:
            return _trim_separators(tokens, start, index)
        if Tag.CONTEXT_DELIMITER in token.possibilities and _is_separator(tokens[index - 1]):
            return _trim_separators(tokens, start, index)
    return _trim_separators(tokens, start, len(tokens))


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
        if not _is_separator(part):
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
    for token in (left, right):
        text = parser.filename[tokens[start].index:token.index + len(token.content)]
        if _find_series(parser, text):
            return True
    return False
