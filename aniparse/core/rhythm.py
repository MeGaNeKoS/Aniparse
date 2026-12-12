from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from aniparse.core import constant
from aniparse.core.token_tags import Tag

if TYPE_CHECKING:
    from aniparse.core.token import Token, Tokens

MAX_INDEX_DIGITS = 3


@dataclass
class BracketGroup:
    """Represents a bracket group with its positional metadata."""
    group_index: int          # 0-based index among all bracket groups
    open_pos: int             # token list index of the open bracket
    close_pos: int            # token list index of the close bracket
    is_first: bool = False    # is this the first bracket group?
    is_last: bool = False     # is this the last bracket group?
    starts_filename: bool = False  # does it start at position 0?


@dataclass
class DelimiterProfile:
    primary: str | None = None
    counts: dict[str, int] = field(default_factory=dict)
    is_uniform: bool = False
    file_index_end: int | None = None
    bracket_groups: list[BracketGroup] = field(default_factory=list)

    def labeled_brackets(self, token_list: list[Token]) -> list[tuple[int, list[Token], int]]:
        return [
            (group.open_pos, token_list[group.open_pos + 1:group.close_pos], group.close_pos)
            for group in self.bracket_groups
            if Tag.BRACKET in token_list[group.open_pos].possibilities
            and Tag.BRACKET in token_list[group.close_pos].possibilities
        ]


def analyze_delimiters(tokens: Tokens) -> DelimiterProfile:
    """Analyze delimiter patterns across all tokens outside brackets."""
    profile = DelimiterProfile()
    counts: dict[str, int] = {}
    in_bracket = 0

    for token in tokens:
        if token.content in constant.OPEN_BRACKETS:
            in_bracket += 1
            continue
        if token.content in constant.CLOSE_BRACKETS:
            in_bracket = max(0, in_bracket - 1)
            continue
        if in_bracket > 0:
            continue

        if len(token.content) == 1 and token.content in constant.DELIMITERS:
            c = token.content
            counts[c] = counts.get(c, 0) + 1

    profile.counts = counts
    _detect_bracket_groups(tokens, profile)
    if not counts:
        return profile

    profile.primary = max(counts, key=counts.get)
    unique_types = set(counts.keys())
    profile.is_uniform = len(unique_types) == 1

    _detect_file_index(tokens, profile)
    return profile


def _detect_file_index(tokens: Tokens, profile: DelimiterProfile):
    """Detect leading number + delimiter file index pattern like '01. title here'."""
    token_list = tokens.tokens
    if len(token_list) < 3:
        return

    first = token_list[0]
    second = token_list[1]

    if not first.content.isdigit():
        return
    if len(second.content) != 1 or second.content not in constant.DELIMITERS:
        return

    sep = second.content
    rest_counts = dict(profile.counts)
    rest_counts[sep] = rest_counts.get(sep, 1) - 1
    if rest_counts[sep] <= 0:
        del rest_counts[sep]

    if rest_counts:
        rest_primary = max(rest_counts, key=rest_counts.get)
        if sep != rest_primary:
            profile.file_index_end = 2


def is_leading_file_index(sequence: Tokens, profile: DelimiterProfile) -> bool:
    tokens = sequence.tokens
    if not tokens:
        return False
    token = tokens[0]
    if token.index or token.possibilities.keys() - {Tag.FILE_INDEX} or len(tokens) < 4:
        return False
    if len(token.content) > MAX_INDEX_DIGITS or not token.content.isdecimal():
        return False

    spaces = (constant.SPACE, constant.UNDERSCORE)
    if tokens[1].content == constant.DOT:
        return tokens[2].content in spaces

    if tokens[1].content not in spaces or tokens[2].content != "[":
        return False
    group = tokens[3].bracket_group
    if not group or group.open_pos != 2:
        return False
    if any(item.possibilities.keys() & constant.BASE_METADATA_LABELS or item.content.isdecimal()
           for item in tokens[3:group.close_pos]):
        return False
    first_word = next((item for item in tokens[group.close_pos + 1:] if item.content not in spaces), None)
    if not first_word or first_word.content in constant.DASHES or first_word.content in constant.BRACKETS:
        return False
    if token.content.startswith("0") or profile.file_index_end is not None:
        return True
    if group.close_pos != group.open_pos + 2 or tokens[3].possibilities:
        return False
    return any(item.content.isdecimal() and not item.bracket_group
               for item in sequence.loop_forward(first_word))

def _detect_bracket_groups(tokens: Tokens, profile: DelimiterProfile):
    """Detect bracket groups and annotate tokens with their bracket group info."""
    token_list = tokens.tokens
    matched_closes = {}
    open_brackets = []
    for position, token in enumerate(token_list):
        token.bracket_group = None
        expected_close = constant.BRACKET_PAIRS.get(token.content)
        if expected_close is not None:
            open_brackets.append((position, expected_close))
        elif open_brackets and token.content == open_brackets[-1][1]:
            open_pos, _ = open_brackets.pop()
            matched_closes[open_pos] = position

    groups = []
    position = 0
    while position < len(token_list):
        close_pos = matched_closes.get(position)
        if close_pos is None:
            position += 1
            continue

        group = BracketGroup(group_index=len(groups), open_pos=position, close_pos=close_pos)
        groups.append(group)
        for token in token_list[position + 1:close_pos]:
            token.bracket_group = group
        position = close_pos + 1

    if groups:
        groups[0].is_first = True
        groups[-1].is_last = True
        groups[0].starts_filename = (groups[0].open_pos == 0)

    profile.bracket_groups = groups
