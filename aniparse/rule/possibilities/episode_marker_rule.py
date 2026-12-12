from __future__ import annotations

import re

from aniparse.abstraction.keyword_base import ElementEntry
from aniparse.abstraction.parser_base import AbstractParser, PossibilityRule
from aniparse.core import constant
from aniparse.core.episode_marker import (
    EPISODE_MARKER,
    MARKER_RANGE,
    decimal_episode_number,
)
from aniparse.core.numbers import matches_range_symbol
from aniparse.core.token import Token
from aniparse.core.token_tags import Tag

QUOTES = {"「": "」", "『": "』"}
MARKER_WEIGHT = 1.5


class EpisodeMarkerRule(PossibilityRule):
    @classmethod
    def apply(cls, parser: AbstractParser) -> None:
        previous_end = None
        for match in EPISODE_MARKER.finditer(parser.filename):
            if previous_end is not None:
                separator = MARKER_RANGE.fullmatch(parser.filename, previous_end, match.start())
                if separator:
                    _mark_range(parser, separator.start("separator"))
            previous_end = match.end()
            _mark_episode(parser, match)


def _mark_episode(parser: AbstractParser, match: re.Match) -> None:
    prefix = parser.tokens.get_token(match.start())
    suffix = parser.tokens.get_token(match.start("suffix"))
    if prefix is None or suffix is None:
        return
    quoted = prefix.possibilities.get(Tag.TITLE)
    if quoted and quoted.descriptor == Tag.SEQUENCE_TITLE:
        return
    prefix.add_possibility(Tag.EPISODE, base_score=MARKER_WEIGHT)
    _mark_number(parser.tokens.get_token(match.start("number")))
    if match.group("last"):
        _mark_range(parser, match.start("separator"))
        _mark_number(parser.tokens.get_token(match.start("last")))
    if match.group("second"):
        second = parser.tokens.get_token(match.start("second"))
        second.add_possibility(Tag.EPISODE, base_score=MARKER_WEIGHT)
    suffix.add_possibility(Tag.DELIMITER, base_score=MARKER_WEIGHT)
    _mark_context(parser.tokens.tokens, parser.tokens.get_index(prefix), parser.tokens.get_index(suffix))


def _mark_range(parser: AbstractParser, index: int) -> None:
    token = parser.tokens.get_token(index)
    if token is None:
        return
    if matches_range_symbol(token.content, parser.config.range_separator):
        token.add_possibility(Tag.SEQUENCE_RANGE, base_score=MARKER_WEIGHT)


def _mark_number(token: Token) -> None:
    canonical = decimal_episode_number(token.content)
    entry = ElementEntry(token.content, {Tag.SEQUENCE_NUMBER}, canonical=canonical)
    token.add_possibility(Tag.SEQUENCE_NUMBER, element=entry, base_score=MARKER_WEIGHT)


def _mark_context(tokens: list[Token], start: int, end: int) -> None:
    left = _skip_delimiters(tokens, start - 1, -1)
    right = _skip_delimiters(tokens, end + 1, 1)
    if _is_wrapper(tokens, left, right):
        for bracket in (tokens[left], tokens[right]):
            bracket.remove_possibility(Tag.BRACKET)
            bracket.add_possibility(Tag.DELIMITER, base_score=MARKER_WEIGHT)
        left = _skip_delimiters(tokens, left - 1, -1)
        right = _skip_delimiters(tokens, right + 1, 1)

    if right + 1 < len(tokens) and Tag.RELEASE_VERSION in tokens[right + 1].possibilities:
        right = _skip_delimiters(tokens, right + 2, 1)
    if left >= 0 and tokens[left].content in QUOTES.values():
        _mark_quote(tokens, left, Tag.SERIES_TITLE)
    if right < len(tokens) and (tokens[right].content in QUOTES or tokens[right].content in constant.OPEN_PARENS):
        _mark_quote(tokens, right, Tag.SEQUENCE_TITLE)


def _skip_delimiters(tokens: list[Token], index: int, step: int) -> int:
    while 0 <= index < len(tokens) and Tag.DELIMITER in tokens[index].possibilities:
        index += step
    return index


def _is_wrapper(tokens: list[Token], left: int, right: int) -> bool:
    return (left >= 0 and right < len(tokens)
            and constant.BRACKET_PAIRS.get(tokens[left].content) == tokens[right].content)


def _mark_quote(tokens: list[Token], index: int, tag: Tag) -> None:
    if tag == Tag.SERIES_TITLE:
        start = next((i for i in range(index - 1, -1, -1) if tokens[i].content in constant.BRACKETS), -1)
        end = index
    else:
        start = index
        end = next((i for i in range(index + 1, len(tokens)) if tokens[i].content in constant.BRACKETS), -1)
    if start < 0 or end < 0 or constant.BRACKET_PAIRS.get(tokens[start].content) != tokens[end].content:
        return
    inside = tokens[start + 1:end]
    if tokens[start].content in constant.OPEN_PARENS:
        if any(token.possibilities for token in inside):
            return
        if not any("\u3040" <= c <= "\u9fff" for token in inside for c in token.content):
            return
    for token in inside:
        token.add_possibility(tag, base_score=MARKER_WEIGHT)
