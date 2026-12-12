from __future__ import annotations

import re
from typing import Iterator

from aniparse.core.constant import BASE_METADATA_LABELS, VIDEO_RESOLUTION_SUFFIXES
from aniparse.core.episode_marker import marker_spans
from aniparse.core.token import Token, Tokens
from aniparse.core.token_tags import Tag
from aniparse.wordlist import WordListManager

_L = r"a-zA-Z\u00C0-\u024F\u1E00-\u1EFF"  # ASCII + Latin Extended + Latin Additional
_CJK = r"\u3001-\u300B\u3012-\u303F\u3040-\u309F\u30A0-\u30FF\u4E00-\u9FFF\uF900-\uFAFF"  # CJK + Hiragana + Katakana
METADATA_WORD = re.compile(r"(?<![A-Za-z])([A-Za-z]+)(?:[0-9]+[A-Za-z]*)?(?![A-Za-z0-9])")
MIXED_TOKEN_REGEX = re.compile(
    r"\d+(?:st|nd|rd|th)"  # ordinals: 1st, 2nd, 3rd, 4th
    rf"|[{_CJK}]+"  # CJK/Japanese character sequences
    rf"|[a-z\u00E0-\u024F\u1E00-\u1EFF][A-Z\u00C0-\u024F\u1E00-\u1EFF]+"
    rf"|[A-Z\u00C0-\u024F\u1E00-\u1EFF]?[a-z\u00E0-\u024F\u1E00-\u1EFF]+"
    rf"|[A-Z\u00C0-\u024F\u1E00-\u1EFF]+"
    r"|\d+"
    rf"|[^{_L}{_CJK}\d]",
)


class Tokenizer:

    def __init__(self, filename: str, wordlist_manager: WordListManager):
        self.filename = filename
        self.wordlist_manager = wordlist_manager
        self.tokens = Tokens()

    def tokenize(self) -> Tokens:
        for content, start_pos in self.generate_tokens():
            self.tokens.add_token(Token(content=content, index=start_pos))
        return self.tokens

    def generate_tokens(self) -> Iterator[tuple[str, int]]:
        start = 0
        for left, right in marker_spans(self.filename):
            yield from self._tokens_between(start, left)
            yield self.filename[left:right], left
            start = right
        yield from self._tokens_between(start, len(self.filename))

    def _tokens_between(self, start: int, end: int) -> Iterator[tuple[str, int]]:
        consumed = start
        for match in MIXED_TOKEN_REGEX.finditer(self.filename, start, end):
            if match.start() < consumed:
                continue
            consumed = match.start()
            for word in self._metadata_words(match, end):
                yield word, consumed
                consumed += len(word)

    def _metadata_words(self, piece: re.Match[str], end: int) -> tuple[str, ...]:
        if piece.end() == end or not self.filename[piece.end()].isalnum():
            return (piece.group(),)
        word = METADATA_WORD.match(self.filename, piece.start(), end)
        if not word or word.end() <= piece.end():
            return (piece.group(),)

        after_number = piece.start() > 0 and self.filename[piece.start() - 1].isdecimal()
        if not after_number and self._is_metadata_word(word.group()):
            return (word.group(),)
        if pair := self._attached_video_codec(word, after_number):
            return pair
        if not after_number and piece.end() < word.end(1) < word.end() and self._matches_metadata_prefix(word):
            return (word.group(1),)
        return (piece.group(),)

    def _is_metadata_word(self, word: str) -> bool:
        return any(entry.categories & BASE_METADATA_LABELS for entry in self.wordlist_manager.find(word))

    def _attached_video_codec(self, word: re.Match[str], after_number: bool) -> tuple[str, str] | None:
        if len(word.group(1)) < 2 or not word.group()[-1].isdecimal():
            return None
        prefix = word.group(1)[:-1]
        codec = word.group()[len(prefix):]
        if not any(Tag.VIDEO_TERM in entry.categories for entry in self.wordlist_manager.find(codec)):
            return None
        if after_number:
            if prefix.lower() in VIDEO_RESOLUTION_SUFFIXES:
                return prefix, codec
        elif self._is_metadata_word(prefix):
            return prefix, codec
        return None

    def _matches_metadata_prefix(self, word: re.Match[str]) -> bool:
        for entry in self.wordlist_manager.find(word.group(1)):
            for pattern, groups in entry.regex_dict.items():
                if not any(tags & BASE_METADATA_LABELS for tags in groups.values()):
                    continue
                match = re.compile(pattern, re.IGNORECASE).match(self.filename, word.start())
                if match and match.end() >= word.end():
                    return True
        return False
