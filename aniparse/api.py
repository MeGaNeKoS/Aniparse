"""Public API: Aniparse class (configurable) and parse() convenience wrapper."""
from __future__ import annotations

import ntpath
import re

from aniparse import keyword
from aniparse.config import ParserConfig
from aniparse.core import constant
from aniparse.core.constant import DEFAULT_PROVIDER_NAME
from aniparse.core.defaults import build_default_score, build_default_possibilities
from aniparse.core.parser import Parser
from aniparse.core.filename import split_media_extension
from aniparse.wordlist import InMemoryWordListProvider, WordListManager


def _is_metadata_group(text: str, words: WordListManager) -> bool:
    if set(text.lower().split()) & constant.BASE_METADATA_INDICATORS:
        return True
    return any(entry.categories & constant.BASE_METADATA_LABELS for entry in words.find(text.strip()))


def _split_on_pipe(filename: str, words: WordListManager) -> list[str]:
    if constant.PIPE not in filename:
        return [filename.strip()]

    stem, extension = split_media_extension(filename)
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
    segments[0] += extension
    return segments + alternatives


def _build_default_wordlist() -> WordListManager:
    provider = InMemoryWordListProvider()
    manager = WordListManager()
    manager.add_provider(DEFAULT_PROVIDER_NAME, provider)
    for word in keyword.DEFAULT_KEYWORD:
        provider.add_word(word)
    return manager


def _parse_folder_segment(segment: str, wlm, config) -> dict | None:
    """Parse a single folder segment and return its result dict."""
    segment = segment.strip()
    if not segment:
        return None
    parser = Parser(
        filename=segment,
        word_list_manager=wlm,
        possibilities=build_default_possibilities(),
        score=build_default_score(),
        config=config,
    )
    return parser.parse(debug=False)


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


def _merge_folder_context(result: dict, folder: str, wlm, config):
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
        seg_result = _parse_folder_segment(seg, wlm, config)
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
    """Configurable anime filename parser.

    Example::

        # Custom instance
        parser = Aniparse(wordlist_provider=my_wlm)
        result = parser.parse("[Group] Title - 01 [1080p].mkv")

        # Or just use the module-level convenience function
        import aniparse
        result = aniparse.parse("[Group] Title - 01 [1080p].mkv")
    """

    def __init__(self, wordlist_provider: WordListManager = None,
                 config: ParserConfig = None):
        self._wlm = wordlist_provider or _build_default_wordlist()
        self._config = config or ParserConfig()

    def parse(self, filename: str = "", *, folder: str = None, path: str = None,
              debug: bool = False) -> dict | None:
        """Parse an anime filename and return structured metadata.

        Args:
            filename: The filename to parse.
            folder: Optional folder name for context.
            path: If provided, splits into folder + filename automatically.
            debug: If True, include token scoring breakdown in output.

        Returns:
            Metadata dict matching the output.ts schema, or None if empty.
        """
        if path:
            directory, basename = ntpath.split(path)
            folder = folder or directory
            filename = filename or basename
        if not filename:
            return None

        score = build_default_score()
        possibilities = build_default_possibilities()
        primary, *alternatives = _split_on_pipe(filename, self._wlm)

        parser = Parser(
            filename=primary,
            word_list_manager=self._wlm,
            possibilities=possibilities,
            score=score,
            config=self._config,
        )

        result = parser.parse(debug=debug)
        if result is None:
            return None

        result["file_name"] = filename

        if alternatives:
            for alt in alternatives:
                alt = alt.strip()
                if not alt:
                    continue
                alt_parser = Parser(
                    filename=alt,
                    word_list_manager=self._wlm,
                    possibilities=build_default_possibilities(),
                    score=build_default_score(),
                    config=self._config,
                )
                alt_result = alt_parser.parse(debug=False)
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
            _merge_folder_context(result, folder, self._wlm, self._config)

        return result


# Lazy default instance
_default: Aniparse | None = None


def parse(filename: str = "", *, folder: str = None, path: str = None,
          wordlist_provider: WordListManager = None,
          debug: bool = False) -> dict | None:
    """Convenience wrapper using a default Aniparse instance.

    Args:
        filename: The filename to parse.
        folder: Optional folder name for context.
        path: If provided, splits into folder + filename automatically.
        wordlist_provider: Custom WordListManager. Uses default if None.
        debug: If True, include token scoring breakdown in output.

    Returns:
        Metadata dict matching the output.ts schema, or None if empty.
    """
    if wordlist_provider:
        return Aniparse(wordlist_provider=wordlist_provider).parse(
            filename, folder=folder, path=path, debug=debug
        )

    global _default
    if _default is None:
        _default = Aniparse()
    return _default.parse(filename, folder=folder, path=path, debug=debug)
