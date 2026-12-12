"""Public API: Aniparse class (configurable) and parse() convenience wrapper."""
from __future__ import annotations

import ntpath
import re
from typing import Callable, Iterable

from aniparse.abstraction.keyword_base import ElementEntry, WordListProvider
from aniparse.config import ParserConfig
from aniparse.core import constant
from aniparse.core.defaults import Rule, build_rules, validate_rule
from aniparse.core.filename import split_media_extension, subtitle_fields
from aniparse.core.parser import Parser
from aniparse.core.token_tags import Tag
from aniparse.wordlist import InMemoryWordListProvider, WordListManager


def _is_metadata_group(text: str, words: WordListManager) -> bool:
    if set(text.lower().split()) & constant.BASE_METADATA_INDICATORS:
        return True
    return any(entry.categories & constant.BASE_METADATA_LABELS for entry in words.find(text.strip()))


def _split_on_pipe(filename: str, words: WordListManager, use_default_rules: bool) -> list[str]:
    if constant.PIPE not in filename:
        primary = filename.strip()
        return [primary] if primary else []

    stem, extension = split_media_extension(filename)
    if use_default_rules and extension[1:].lower() in constant.SUBTITLE_EXTENSIONS:
        start = min(subtitle_fields(stem, words), default=len(stem))
        stem, extension = stem[:start], stem[start:] + extension
    stack = []
    groups = {}
    for index, char in enumerate(stem):
        if char in constant.OPEN_BRACKETS:
            stack.append(index)
        elif stack and constant.BRACKET_PAIRS[stem[stack[-1]]] == char:
            groups[stack.pop()] = index

    segments = []
    primary = []
    alternatives = []
    index = 0
    while index < len(stem):
        char = stem[index]
        if char == constant.PIPE:
            segments.append("".join(primary).strip())
            primary = []
            index += 1
            continue
        if index not in groups:
            primary.append(char)
            index += 1
            continue
        end = groups[index]
        group = stem[index:end + 1]
        parts = group[1:-1].split(constant.PIPE)
        if (len(parts) > 1 and char in constant.OPEN_PARENS
                and primary and not _is_metadata_group(parts[0], words)):
            alternatives.extend(parts)
            if end + 1 < len(stem) and stem[end + 1].isspace():
                index = end + 2
                continue
        else:
            primary.append(group.replace(constant.PIPE, " "))
        index = end + 1

    segments.append("".join(primary).strip())
    segments.extend(part.strip() for part in alternatives)
    segments = [part for part in segments if part]
    if segments:
        segments[0] += extension
    return segments


_build_default_wordlist = WordListManager.with_defaults


def _title_provider(titles: Iterable[str] | WordListProvider | None) -> WordListProvider | None:
    if titles is None or isinstance(titles, WordListProvider):
        return titles
    if isinstance(titles, (str, bytes)):
        raise TypeError("Pass titles as a collection of strings, such as ['Beyblade X']")
    provider = InMemoryWordListProvider()
    for title in titles:
        if not isinstance(title, str):
            raise TypeError("Each series title must be a string")
        if not title.strip():
            raise ValueError("Series titles cannot be blank")
        provider.add_word(ElementEntry(title.strip(), {Tag.SERIES_TITLE}))
    return provider


def _reinterpret_folder_result(result: dict) -> dict:
    """Reinterpret folder parse results: bare episodes become seasons."""
    if not result or not result.get("series"):
        return result
    series = result["series"][0]
    # A folder with only episode(s) and no title/season/type → treat as season
    has_title = "title" in series
    has_season = "season" in series
    has_type = "type" in series
    has_episode = "episode" in series
    if has_episode and not has_title and not has_season and not has_type:
        series["season"] = series.pop("episode")
    return result


def _merge_folder_context(result: dict, folder: str, parse_segment: Callable[[str], dict | None]):
    """Parse folder segments and gap-fill into the filename result."""
    segments = re.split(r'[/\\]', folder)
    segments = [s for s in segments if s.strip()]
    if not segments:
        return

    # Parse each segment outermost-first, layer into combined context
    # Inner segments override outer for same series-level fields
    combined_series = {}
    _SERIES_FIELDS = ("title", "season", "year", "type")

    for seg in segments:
        seg_result = parse_segment(seg.strip())
        if not seg_result:
            continue
        seg_result = _reinterpret_folder_result(seg_result)
        if seg_result.get("series"):
            seg_series = seg_result["series"][0]
            for field in _SERIES_FIELDS:
                if field in seg_series:
                    combined_series[field] = seg_series[field]

    if not combined_series:
        return

    # Gap-fill into result's series[0]
    result.setdefault("series", [{}])
    file_series = result["series"][0]
    for field in _SERIES_FIELDS:
        if field in combined_series and field not in file_series:
            file_series[field] = combined_series[field]

    result["folder_name"] = folder


class Aniparse:
    """Parse filenames using a reusable title library, keyword manager and rules.

    Pass titles as an iterable of names or a WordListProvider. Pass rule classes
    to extend the default rules, or set use_default_rules=False to replace them.
    """

    def __init__(self, wordlist_provider: WordListManager | None = None,
                 config: ParserConfig | None = None, *,
                 titles: Iterable[str] | WordListProvider | None = None,
                 rules: Iterable[Rule] = (),
                 use_default_rules: bool = True):
        self._wlm = wordlist_provider if wordlist_provider is not None else WordListManager.with_defaults()
        self._config = config or ParserConfig()
        self._titles = _title_provider(titles)
        self._rules = tuple(rules)
        for rule in self._rules:
            validate_rule(rule)
        self._use_default_rules = use_default_rules

    def _parse_segment(self, filename: str, debug: bool = False) -> dict | None:
        possibilities, score = build_rules(self._rules, self._use_default_rules)
        parser = Parser(
            filename=filename,
            word_list_manager=self._wlm,
            possibilities=possibilities,
            score=score,
            config=self._config,
            title_provider=self._titles,
        )
        return parser.parse(debug=debug)

    def parse(self, filename: str = "", *, folder: str | None = None, path: str | None = None,
              debug: bool = False) -> dict | None:
        """Return metadata for a filename or path, or None for empty input.

        Explicit filename and folder arguments take precedence over path components.
        Folder context fills missing series fields. Set debug=True for token scores.
        """
        if path:
            directory, basename = ntpath.split(path)
            folder = folder or directory
            filename = filename or basename
        if not filename:
            return None

        segments = _split_on_pipe(filename, self._wlm, self._use_default_rules)
        if not segments:
            return None
        primary, *alternatives = segments
        result = self._parse_segment(primary, debug=debug)
        if result is None:
            return None

        result["file_name"] = filename

        if alternatives:
            for alt in alternatives:
                alt_result = self._parse_segment(alt)
                if alt_result and alt_result.get("series"):
                    alt_series = alt_result["series"][0]
                    alt_entry = {}
                    if "title" in alt_series:
                        alt_entry["title"] = alt_series["title"]
                    if alt_entry:
                        series = result.setdefault("series", [])
                        if series and "episode" in alt_series:
                            series[0].setdefault("episode", alt_series["episode"])
                        series.append(alt_entry)

        if folder:
            _merge_folder_context(result, folder, self._parse_segment)

        return result


# Lazy default instance
_default: Aniparse | None = None


def parse(filename: str = "", *, folder: str | None = None, path: str | None = None,
          wordlist_provider: WordListManager | None = None, debug: bool = False,
          config: ParserConfig | None = None,
          titles: Iterable[str] | WordListProvider | None = None,
          rules: Iterable[Rule] = (), use_default_rules: bool = True) -> dict | None:
    """Parse a filename or path with the same settings accepted by Aniparse.

    Reuse an Aniparse instance to index a title collection once for many files.
    """
    global _default
    if wordlist_provider is not None or config is not None or titles is not None or rules or not use_default_rules:
        parser = Aniparse(wordlist_provider, config, titles=titles, rules=rules,
                          use_default_rules=use_default_rules)
    else:
        if _default is None:
            _default = Aniparse()
        parser = _default
    return parser.parse(filename, folder=folder, path=path, debug=debug)
