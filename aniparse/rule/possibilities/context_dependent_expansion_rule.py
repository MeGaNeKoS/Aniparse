from typing import Union

from aniparse.core import constant
from aniparse.abstraction.parser_base import PossibilityRule, AbstractParser
from aniparse.core.numbers import matches_range_symbol
from aniparse.core.token_tags import Tag
from aniparse.core.token import Token
from aniparse.keyword.CONTEXT_DEPENDENT import LOCALIZED_TERMS


class LocalizedMetadataPossibilityRule(PossibilityRule):
    @classmethod
    def apply(cls, parser: AbstractParser):
        for token in parser.tokens:
            if Tag.CONTEXT_DEPENDENT not in token.possibilities or token.content not in LOCALIZED_TERMS:
                continue
            token.remove_possibility(Tag.CONTEXT_DEPENDENT)
            if cls._is_localized_metadata(parser, token):
                token.add_possibility(LOCALIZED_TERMS[token.content])

    @staticmethod
    def _is_localized_metadata(parser: AbstractParser, token: Token) -> bool:
        if Tag.TITLE in token.possibilities:
            return False
        group = token.bracket_group
        if group:
            tokens = parser.tokens.tokens
            if tokens[group.open_pos].content in ("「", "『"):
                return False
            return all(
                item.content in LOCALIZED_TERMS
                or item.content in constant.DELIMITERS
                or item.content == constant.PIPE
                or item.possibilities.keys() & constant.BASE_METADATA_LABELS
                for item in tokens[group.open_pos + 1:group.close_pos]
            )

        for following in parser.tokens.loop_forward(token):
            if Tag.DELIMITER in following.possibilities:
                continue
            if following.content in constant.OPEN_BRACKETS:
                break
            if following.content not in LOCALIZED_TERMS and not following.possibilities.keys() & constant.BASE_METADATA_LABELS:
                return False
        has_title_text = False
        for previous in parser.tokens.loop_backward(token):
            if previous.bracket_group:
                continue
            if previous.content in constant.DASHES:
                if not has_title_text or LOCALIZED_TERMS[token.content] == Tag.LANGUAGE:
                    return False
                continue
            if Tag.DELIMITER in previous.possibilities:
                continue
            if Tag.SEQUENCE_NUMBER in previous.possibilities and not previous.possibilities.keys() & constant.BASE_METADATA_LABELS:
                return True
            if not previous.possibilities:
                has_title_text = True
        return False


class ContextDependentExpansionPossibilityRule(PossibilityRule):
    @classmethod
    def apply(cls, parser: AbstractParser):
        for token in parser.tokens:
            if not token or not token.content:
                continue

            if Tag.CONTEXT_DEPENDENT not in token.possibilities:
                continue

            word = token.content.upper()

            # Range connectors (+ and &) — propagate prev possibilities to next token
            if matches_range_symbol(word, parser.config.range_connectors):
                if Tag.SEQUENCE_RANGE not in token.possibilities:
                    cls.handle_plus(parser, token)
                continue

            # If token is a delimiter char, convert to DELIMITER
            if word in constant.DELIMITERS:
                token.remove_possibility(Tag.CONTEXT_DEPENDENT)
                token.add_possibility(Tag.DELIMITER)
                continue

            # If the keyword entry has regex patterns (designed for glued forms
            # like PART3), but appears separated from a digit (e.g. "part 2"),
            # handle based on context: in brackets → SEQUENCE_PART, in title → demote number.
            entry = token.possibilities[Tag.CONTEXT_DEPENDENT].element
            if entry and entry.regex_dict:
                next_token = cls.get_next_relevant_token(parser, token)
                if next_token and next_token.content.isdigit():
                    if token.bracket_group:
                        token.add_possibility(Tag.SEQUENCE_PART)
                    else:
                        next_token.remove_possibility(Tag.SEQUENCE_NUMBER)

            # Generic fallback: remove CONTEXT_DEPENDENT → title candidate.
            token.remove_possibility(Tag.CONTEXT_DEPENDENT)

    @classmethod
    def handle_plus(cls, parser: AbstractParser, token: Token):
        prev_token = cls.get_previous_relevant_token(parser, token)
        next_token = cls.get_next_relevant_token(parser, token)

        if prev_token and next_token:
            for category, descriptors in prev_token.possibilities.items():
                if not next_token.content.isdigit() and category in [
                    Tag.SEQUENCE_NUMBER,
                ]:
                    continue
                next_token.add_possibility(descriptors.descriptor)

    @staticmethod
    def get_next_relevant_token(parser: AbstractParser, current_token: Token) -> Union[Token, None]:
        for next_token in parser.tokens.loop_forward(current_token):
            if next_token.content in constant.DELIMITERS or next_token.content in constant.BRACKETS:
                continue
            return next_token
        return None

    @staticmethod
    def get_previous_relevant_token(parser, current_token) -> Union[Token, None]:
        for prev_token in parser.tokens.loop_backward(current_token):
            if prev_token.content in constant.DELIMITERS or prev_token.content in constant.BRACKETS:
                continue
            return prev_token
        return None
