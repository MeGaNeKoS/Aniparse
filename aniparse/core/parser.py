from __future__ import annotations

import logging
import re
import warnings
from collections.abc import Callable, Iterator
from typing import List

from aniparse.abstraction.keyword_base import ElementEntry, WordListProvider
from aniparse.abstraction.parser_base import AbstractParser, Possibilities
from aniparse.abstraction.score_base import Score
from aniparse.config import ParserConfig
from aniparse.core.compose import compose
from aniparse.core.filename import split_media_extension
from aniparse.core.numbers import matches_range_symbol
from aniparse.core.resolve import calculate_confidence, resolve
from aniparse.core.rhythm import analyze_delimiters
from aniparse.core.token import Token, Tokens
from aniparse.core.token_tags import Tag
from aniparse.core.tokenizer import Tokenizer
from aniparse.keyword import EPISODE_TOTAL
from aniparse.rule.possibilities.known_title import attached_sequence_prefix
from aniparse.rule.possibilities.subtitle_suffix_rule import SubtitleSuffixRule
from aniparse.rule.possibilities.title_rule import TitlePossibilityRule
from aniparse.wordlist import WordListManager

logger = logging.getLogger(__name__)


def _both_have_regex(p_entries, s_entries):
    """Return True if both sides have at least one entry with regex patterns."""
    return (any(e.regex_dict for e in p_entries)
            and any(e.regex_dict for e in s_entries))


class BaseParser(AbstractParser):
    def __init__(self,
                 filename: str,
                 word_list_manager: WordListManager,
                 possibilities: Possibilities = None,
                 score: Score = None,
                 config: ParserConfig = None, *,
                 title_provider: WordListProvider | None = None):
        stem, _ = split_media_extension(filename)
        self.tokens: Tokens = Tokenizer(stem, word_list_manager).tokenize()
        self._filename = filename
        self.word_list_manager = word_list_manager
        self.title_provider = title_provider
        self.config = config or ParserConfig()

        self.possibilities = possibilities or Possibilities()
        self.warn = []

        if score is None:
            self.score: Score = Score()
        else:
            self.score: Score = score

        self._exact_suffix_start = None
        if SubtitleSuffixRule in self.possibilities:
            self._exact_suffix_start = SubtitleSuffixRule.separate(self)
        self.delimiter_profile = analyze_delimiters(self.tokens)
        self.processed_entries = set()

    @staticmethod
    def get_entry_id(token: Token, entry: ElementEntry):
        return f"{id(token)}_{id(entry)}"

    def process_entry(self, word: str, tokens: list[Token], entry: ElementEntry):
        """Process a single entry for a word."""
        if entry is EPISODE_TOTAL and not matches_range_symbol(word, self.config.range_total):
            return
        entry_id = self.get_entry_id(tokens[0], entry)
        self.add_possibility(tokens, entry)
        if entry_id in self.processed_entries:
            return
        self.processed_entries.add(entry_id)
        self.process_regex_matches(tokens[-1], entry)

    @staticmethod
    def add_possibility(tokens: list[Token], entry: ElementEntry):
        """Process category sets of an entry."""
        for category_set in entry.categories:
            for token in tokens:
                token.add_possibility(category_set, element=entry)

    def process_regex_matches(self, token: Token, entry: ElementEntry):
        """Process regex matches for a word."""
        for regex, group_possibilities in entry.regex_dict.items():
            with warnings.catch_warnings(record=True) as warn:
                for match in re.finditer(regex, self.filename, re.IGNORECASE):
                    if match.start() <= token.index < match.end():
                        for group_idx, possibilities in group_possibilities.items():
                            matched_group_start, matched_group_end = match.span(group_idx)
                            matched_tokens = self.get_matched_tokens_range(matched_group_start, matched_group_end)
                            for target_token in matched_tokens:
                                target_token.add_possibility(possibilities, element=entry, base_score=1.5)
                if warn and any(issubclass(item.category, FutureWarning) for item in warn):
                    logger.warning(f'Warning from "{entry.word}", regex: "{regex}"')
                    self.warn.append((f'Warning from "{entry.word}", regex: "{regex}"', warn))

    def get_matched_tokens_range(self, start: int, end: int) -> List[Token]:
        """Get tokens matched by the regex within a specific range."""
        matched_tokens = []
        for token in self.tokens:
            if start <= token.index < end:
                matched_tokens.append(token)
        return matched_tokens


class ParserProcessor(BaseParser):
    def _keyword_lookup(self) -> Callable[..., Iterator[ElementEntry]]:
        if TitlePossibilityRule in self.possibilities and isinstance(self.word_list_manager, WordListManager):
            return self.word_list_manager.find_keywords
        return self.word_list_manager.find

    def assign_possibilities(self):
        fuzzy = self.config.fuzzy
        threshold = self.config.fuzzy_threshold
        lookup = self._keyword_lookup()
        before_split = len(self.tokens.tokens)
        use_titles = TitlePossibilityRule in self.possibilities
        for index, token in enumerate(self.tokens):
            if use_titles and not token.bracket_group and len(token.content) > 1:
                token = self._split_title_marker(index, token)
            if token is self._exact_suffix_start:
                fuzzy = False
            for entry in lookup(token.content, fuzzy=fuzzy, threshold=threshold):
                self.process_entry(token.content, [token], entry)

        self._resplit_compound_tokens()
        if len(self.tokens.tokens) != before_split:
            self.delimiter_profile = analyze_delimiters(self.tokens)
        self.possibilities.apply_all(self)

    def _split_title_marker(self, index: int, token: Token) -> Token:
        marker = attached_sequence_prefix(self, index)
        if marker is None:
            return token
        tag = Tag.SEASON if marker.upper() == "S" else Tag.EPISODE
        lookup = self._keyword_lookup()
        if not any(tag in entry.categories for entry in lookup(marker)):
            return token
        word = Token(token.content[:-len(marker)], token.index)
        self.tokens.remove_token(token)
        self.tokens.insert(index, word)
        self.tokens.insert(index + 1, Token(marker, token.index + len(word.content)))
        return word

    def _resplit_compound_tokens(self):
        """Split unmatched tokens into sub-tokens that match known keywords."""
        token_list = self.tokens.tokens
        i = 0
        while i < len(token_list):
            token = token_list[i]
            if token.possibilities or len(token.content) < 2 or not token.bracket_group:
                i += 1
                continue
            split = self._find_keyword_split(token.content)
            if split:
                sp, prefix, suffix, p_entries, s_entries = split
                t1 = Token(content=prefix, index=token.index)
                t2 = Token(content=suffix, index=token.index + sp)
                t1.bracket_group = token.bracket_group
                t2.bracket_group = token.bracket_group
                t1.zone = token.zone
                t2.zone = token.zone
                # Replace in token list and register with Tokens container
                token.remove_observer(self.tokens)
                token_list[i:i + 1] = [t1, t2]
                t1.add_observer(self.tokens)
                t2.add_observer(self.tokens)
                self.tokens.lookup_category.setdefault(t1.category, []).append(t1)
                self.tokens.lookup_category.setdefault(t2.category, []).append(t2)
                # Remove old token from lookup
                if token in self.tokens.lookup_category.get(token.category, []):
                    self.tokens.lookup_category[token.category].remove(token)
                t2.split_boundary = True  # mark for compose group-breaking
                for entry in p_entries:
                    self.process_entry(prefix, [t1], entry)
                for entry in s_entries:
                    self.process_entry(suffix, [t2], entry)
                i += 2
            else:
                i += 1

    def _find_keyword_split(self, content):
        """Find a split point where both sides match known keywords.

        Requires both halves to be at least 2 chars, unless both match keywords.
        """
        lookup = self._keyword_lookup()
        # First pass: both sides >= 2 chars
        for sp in range(2, len(content) - 1):
            prefix, suffix = content[:sp], content[sp:]
            p_entries = list(lookup(prefix))
            s_entries = list(lookup(suffix))
            if p_entries and s_entries and _both_have_regex(p_entries, s_entries):
                return (sp, prefix, suffix, p_entries, s_entries)
        # Second pass: allow 1-char halves only when both match and content >= 4 chars
        if len(content) >= 4:
            for sp in (1, len(content) - 1):
                prefix, suffix = content[:sp], content[sp:]
                p_entries = list(lookup(prefix))
                s_entries = list(lookup(suffix))
                if p_entries and s_entries and _both_have_regex(p_entries, s_entries):
                    return (sp, prefix, suffix, p_entries, s_entries)
        return None

    def score_token_possibilities(self):
        for token in self.tokens:
            if not token.possibilities:
                continue
            for label in list(token.possibilities.keys()):
                self.score.calculate(label, token, self.tokens)


class Parser(ParserProcessor):
    def parse(self, debug: bool = False) -> dict | None:
        if not self.tokens.tokens:
            return None

        self.assign_possibilities()
        self.score_token_possibilities()

        resolve(self.tokens)
        confidence = calculate_confidence(self.tokens)
        metadata = compose(self.tokens, self._filename, self.delimiter_profile, self.config)

        result = metadata.to_dict()

        result["_confidence"] = round(confidence, 4)

        if debug:
            result["_debug"] = {
                "tokens": [
                    {
                        "content": t.content,
                        "category": t.category.value,
                        "possibilities": {
                            label.value: {"descriptor": p.descriptor.value, "score": p.score}
                            for label, p in t.possibilities.items()
                        },
                    }
                    for t in self.tokens
                ]
            }

        return result
