from typing import Union

from aniparse.abstraction.parser_base import AbstractParser, PossibilityRule
from aniparse.config import ParserConfig
from aniparse.core import constant
from aniparse.core.episode_marker import EPISODE_PREFIX
from aniparse.core.numbers import parse_integer
from aniparse.core.token import Token
from aniparse.core.token_tags import Tag
from aniparse.rule.possibilities.known_title import is_title_decimal


MAX_INDEX_DIGITS = 3


def get_number_from_ordinal(content, config: ParserConfig) -> str:
    lower = str(content).lower()
    # Word ordinals (first, second, ...)
    val = config.ordinals.get(lower)
    if val:
        return val
    # Numeric ordinals (1st, 22nd, ...) — strip suffix
    for suffix in config.ordinal_suffixes:
        if lower.endswith(suffix):
            num_part = lower[:-len(suffix)]
            if num_part.isdecimal():
                return num_part
    return ""


class NumberPossibilityRule(PossibilityRule):
    @classmethod
    def apply(cls, parser: AbstractParser):
        config = parser.config
        for token in parser.tokens:
            if Tag.SEQUENCE_PREFIX in token.possibilities:
                # Check for ordinal number like 2nd season
                for prev_token in parser.tokens.loop_backward(token):
                    if prev_token.content in constant.DELIMITERS:
                        continue
                    if get_number_from_ordinal(prev_token.content, config).isdigit():
                        prev_token.add_possibility(Tag.SEQUENCE_NUMBER)
                    break

                # SEQUENCE_NUMBER + EPISODE_PREFIX + SEQUENCE_NUMBER →
                # the preceding number is a season number
                poss = token.possibilities[Tag.SEQUENCE_PREFIX]
                if poss.descriptor == Tag.EPISODE and token.content != EPISODE_PREFIX:
                    prev = cls.prev_non_delimiter(parser, token)
                    nxt = cls.next_non_delimiter(parser, token)
                    if (prev and Tag.SEQUENCE_NUMBER in prev.possibilities
                            and nxt and Tag.SEQUENCE_NUMBER in nxt.possibilities):
                        prev.possibilities[Tag.SEQUENCE_NUMBER].descriptor = Tag.SEASON

            # Reduce checking for number that most likely a file checksum
            num_val = parse_integer(token.content)
            if num_val is not None and Tag.FILE_CHECKSUM not in token.possibilities:
                if cls._is_leading_index(parser, token):
                    token.add_possibility(Tag.FILE_INDEX)
                    continue
                if config.year_min <= num_val <= config.year_max:
                    token.add_possibility(Tag.SERIES_YEAR)

                token.add_possibility(Tag.SEQUENCE_NUMBER)

                # Check for episode part suffix (e.g. "111c" → "c" is part)
                next_tok = cls.next_non_delimiter(parser, token)
                if (next_tok and len(next_tok.content) == 1
                        and next_tok.content.isalpha()
                        and next_tok.index == token.index + len(token.content)
                        and Tag.SEQUENCE_PREFIX not in next_tok.possibilities):
                    next_tok.add_possibility(Tag.SEQUENCE_PART, base_score=1.5)

                # Common bare resolution values (e.g. "1080" without "p")
                if num_val in constant.COMMON_RESOLUTIONS:
                    token.add_possibility(Tag.VIDEO_RESOLUTION)

                # Remove EPISODE_PREFIX if wrongly added before
                if Tag.SEQUENCE_PREFIX in token.possibilities:
                    token.remove_possibility(Tag.SEQUENCE_PREFIX)

                prev_token = cls.prev_non_delimiter(parser, token)
                next_token = cls.next_non_delimiter(parser, token)

                if not prev_token or (
                    not next_token
                    and parser.tokens.tokens[0].possibilities.keys() != {Tag.FILE_INDEX}
                    and not cls._separated_by_dot(parser, prev_token, token)
                ):
                    token.add_possibility(Tag.FILE_INDEX)

                if prev_token and prev_token.content not in constant.BRACKETS:
                    if Tag.SEQUENCE_PREFIX in prev_token.possibilities:
                        token.add_possibility(Tag.SEQUENCE_NUMBER)

                if next_token and next_token.content not in constant.BRACKETS:
                    for episode_range in parser.tokens.loop_forward(token, next_token):
                        if not episode_range:
                            break

                        if episode_range.content not in config.range_separator:
                            continue
                        if (
                                next_token.content.isdecimal() or
                                Tag.SEQUENCE_NUMBER in next_token.possibilities or
                                Tag.SEQUENCE_PREFIX in next_token.possibilities or
                                Tag.SEQUENCE_NUMBER in next_token.possibilities
                        ):
                            if Tag.SEQUENCE_RANGE not in next_token.possibilities:
                                episode_range.add_possibility(Tag.SEQUENCE_RANGE)
                                next_token.add_possibility(Tag.SEQUENCE_NUMBER)

                    if get_number_from_ordinal(token.content + next_token.content, config).isdigit():
                        token.add_possibility(Tag.SEQUENCE_NUMBER)
                        token.remove_possibility(Tag.SEQUENCE_NUMBER)
                        next_token.add_possibility(Tag.SEQUENCE_NUMBER)

                    cls._mark_audio_channels(parser, token, next_token)

    @classmethod
    def _mark_audio_channels(cls, parser: AbstractParser, left: Token, right: Token) -> None:
        if not right.content.isdecimal() or len(right.content) > 2:
            return
        if Tag.VIDEO_TERM in left.possibilities or right.possibilities.keys() & {Tag.VIDEO_TERM, Tag.VIDEO_RESOLUTION}:
            return
        if not cls._separated_by_dot(parser, left, right):
            return
        if is_title_decimal(parser, left, right):
            return
        if Tag.AUDIO_TERM in left.possibilities:
            right.add_possibility(Tag.AUDIO_TERM, base_score=1.5)
        elif cls._is_channel_layout(parser, left, right):
            left.add_possibility(Tag.AUDIO_TERM, base_score=1.5)
            right.add_possibility(Tag.AUDIO_TERM, base_score=1.5)
        else:
            return
        separator = parser.tokens.find_next(left)
        separator.add_possibility(Tag.AUDIO_TERM, base_score=0.5)

    @staticmethod
    def _separated_by_dot(parser: AbstractParser, left: Token, right: Token) -> bool:
        return left.content.isdecimal() and parser.filename[left.index + len(left.content):right.index] == constant.DOT

    @classmethod
    def _is_channel_layout(cls, parser: AbstractParser, left: Token, right: Token) -> bool:
        if len(left.content) != 1 or left.content not in "23456789":
            return False
        previous = cls.prev_non_delimiter(parser, left)
        if previous and Tag.SEQUENCE_PREFIX in previous.possibilities:
            return False
        if previous and Tag.AUDIO_TERM in previous.possibilities:
            return True
        if right.content not in ("0", "1"):
            return False
        if left.bracket_group:
            return True
        following = cls.next_non_delimiter(parser, right)
        if following and following.content in constant.DASHES:
            after_dash = cls.next_non_delimiter(parser, following)
            if after_dash and after_dash.content.isdecimal():
                return False
        return True

    @staticmethod
    def _is_leading_index(parser: AbstractParser, token: Token) -> bool:
        tokens = parser.tokens.tokens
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
        if token.content.startswith("0") or parser.delimiter_profile.file_index_end is not None:
            return True
        if group.close_pos != group.open_pos + 2 or tokens[3].possibilities:
            return False
        return any(item.content.isdecimal() and not item.bracket_group
                   for item in parser.tokens.loop_forward(first_word))

    @staticmethod
    def next_non_delimiter(parser: AbstractParser, current_token: Token) -> Union[Token, None]:
        for next_token in parser.tokens.loop_forward(current_token):
            if Tag.DELIMITER in next_token.possibilities:
                continue
            return next_token
        return None

    @staticmethod
    def prev_non_delimiter(parser, current_token) -> Union[Token, None]:
        for prev_token in parser.tokens.loop_backward(current_token):
            if Tag.DELIMITER in prev_token.possibilities:
                continue
            return prev_token
        return None
