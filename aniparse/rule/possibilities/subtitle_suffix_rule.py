from __future__ import annotations

from aniparse.abstraction.parser_base import AbstractParser, PossibilityRule
from aniparse.core.constant import DOT, SUBTITLE_EXTENSIONS, ZONE_METADATA
from aniparse.core.filename import LANGUAGE_TAG, split_media_extension, subtitle_fields
from aniparse.core.token import Token
from aniparse.core.token_tags import Tag

SUFFIX_WEIGHT = 1.5


class SubtitleSuffixRule(PossibilityRule):
    @classmethod
    def apply(cls, parser: AbstractParser) -> None:
        parser.tokens.restore_suffix()

    @staticmethod
    def separate(parser: AbstractParser) -> Token | None:
        stem, extension = split_media_extension(parser.filename)
        if extension[1:].lower() not in SUBTITLE_EXTENSIONS:
            return None
        fields = subtitle_fields(stem, parser.word_list_manager)
        if fields:
            start = _mark_fields(parser.tokens.tokens, fields)
            parser.tokens.separate_suffix(start)
        if parser.config.fuzzy:
            return _unrecognized_code(parser.tokens.tokens)
        return None


def _mark_fields(tokens: list[Token], fields: dict[int, Tag]) -> int:
    start = len(tokens)
    for offset, tag in fields.items():
        stop = start
        while tokens[start - 1].index > offset:
            start -= 1
        start -= 1
        tokens[start].add_possibility(Tag.DELIMITER)
        for token in tokens[start + 1:stop]:
            token.zone = ZONE_METADATA
            token.add_possibility(tag, base_score=SUFFIX_WEIGHT)
    return start


def _unrecognized_code(tokens: list[Token]) -> Token | None:
    for index in range(len(tokens) - 2, 0, -1):
        if tokens[index].content == DOT:
            label = "".join(token.content for token in tokens[index + 1:])
            return tokens[index + 1] if LANGUAGE_TAG.fullmatch(label) else None
    return None
