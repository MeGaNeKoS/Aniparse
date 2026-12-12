from __future__ import annotations

import os
import re

from aniparse.core.constant import DOT, FILE_EXTENSIONS
from aniparse.core.token_tags import Tag
from aniparse.wordlist import WordListManager

SUBTITLE_FLAGS = frozenset({"forced", "sdh", "cc"})
SUBTITLE_LANGUAGE_CODES = frozenset({
    "ar", "cs", "da", "el", "es", "fa", "fi", "he", "hi", "hu", "id", "it", "ja",
    "ko", "ms", "no", "ro", "sv", "th", "tr", "uk", "vi",
})
LANGUAGE_TAG = re.compile(
    r"([a-z]{2,3})(?:-(?:hans|hant|latn|cyrl))?(?:-(?:[a-z]{2}|[0-9]{3}))?", re.ASCII | re.IGNORECASE,
)


def split_media_extension(filename: str) -> tuple[str, str]:
    stem, suffix = os.path.splitext(filename)
    if suffix[1:].lower() in FILE_EXTENSIONS:
        return stem, suffix
    return filename, ""


def subtitle_fields(stem: str, words: WordListManager) -> dict[int, Tag]:
    fields = {}
    stop = len(stem)
    while (dot := stem.rfind(DOT, 1, stop)) > 0:
        tag = _suffix_tag(stem[dot + 1:stop], words)
        if tag is None:
            break
        fields[dot] = tag
        stop = dot
    return fields


def _suffix_tag(label: str, words: WordListManager) -> Tag | None:
    if label.casefold() in SUBTITLE_FLAGS:
        return Tag.SUBS_TERM
    match = LANGUAGE_TAG.fullmatch(label)
    if not match:
        return None
    code = match.group(1)
    if code.casefold() in SUBTITLE_LANGUAGE_CODES or any(Tag.LANGUAGE in entry.categories for entry in words.find(code)):
        return Tag.LANGUAGE
    return None
