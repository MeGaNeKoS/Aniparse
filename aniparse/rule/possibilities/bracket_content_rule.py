from __future__ import annotations

import re

from aniparse.core import constant
from aniparse.core.numbers import is_numbered_bracket
from aniparse.core.rhythm import analyze_delimiters
from aniparse.abstraction.parser_base import PossibilityRule, AbstractParser
from aniparse.core.token_tags import Tag


LEADING_GROUP = re.compile(r"\[(?:(?P<duplicate>\[)[^\[\]\s]+\](?!\])|[^\[\]\s]+(?P<reversed>\[)(?=[ _]))")


class LeadingBracketPossibilityRule(PossibilityRule):
    @classmethod
    def apply(cls, parser: AbstractParser):
        filename = parser.filename
        if not filename.startswith("["):
            return
        match = LEADING_GROUP.match(filename)
        if not match:
            return

        tokens = parser.tokens
        imbalance = filename.count("[") - filename.count("]")
        if match.group("duplicate") and imbalance == 1:
            extra = tokens.get_token(match.start("duplicate"))
            if not extra or Tag.BRACKET not in extra.possibilities:
                return
            extra.remove_possibility(Tag.BRACKET)
            tokens.remove_token(extra)
        elif match.group("reversed") and imbalance == 2:
            closing = tokens.get_token(match.start("reversed"))
            if not closing or Tag.BRACKET not in closing.possibilities:
                return
            closing.content = constant.BRACKET_PAIRS[closing.content]
        else:
            return
        parser.delimiter_profile = analyze_delimiters(tokens)


class BracketContentPossibilityRule(PossibilityRule):
    """Scan all bracket groups and tag unknown content as release group candidates."""

    @classmethod
    def apply(cls, parser: AbstractParser):
        bracket_groups = parser.delimiter_profile.labeled_brackets(parser.tokens.tokens)

        for group_idx, (open_pos, inside_tokens, close_pos) in enumerate(bracket_groups):
            if not inside_tokens:
                continue

            # Skip first bracket at position 0 — handled by ReleaseGroupRule
            if open_pos == 0 or is_numbered_bracket(inside_tokens):
                continue

            # Check if all non-delimiter tokens are unknown
            has_metadata = False
            has_unknown = False
            for t in inside_tokens:
                non_structural = {k for k in t.possibilities
                                  if k not in (Tag.DELIMITER, Tag.CONTEXT_DELIMITER, Tag.BRACKET)}
                if not non_structural and not t.possibilities:
                    has_unknown = True
                elif non_structural:
                    metadata_labels = Tag.get_optional_info()
                    if any(k in metadata_labels for k in non_structural):
                        has_metadata = True
                    else:
                        has_unknown = True

            if has_unknown and not has_metadata:
                first_at_zero = bracket_groups[0][0] == 0
                is_last = (group_idx == len(bracket_groups) - 1)
                # Skip release group tagging if first bracket already serves as release group
                if first_at_zero:
                    continue
                score = 1.0 if is_last else 0.5
                for t in inside_tokens:
                    if not t.possibilities or Tag.DELIMITER in t.possibilities or Tag.CONTEXT_DELIMITER in t.possibilities:
                        t.add_possibility(Tag.RELEASE_GROUP, base_score=score)
