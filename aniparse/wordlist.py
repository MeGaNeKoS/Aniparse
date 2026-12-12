from collections import defaultdict
from difflib import SequenceMatcher
from typing import Optional, Dict, List, Iterator

from aniparse.abstraction.keyword_base import WordListProvider
from aniparse.core.constant import DEFAULT_PROVIDER_NAME
from aniparse.core.token_tags import Tag
from aniparse.keyword import DEFAULT_KEYWORD, ElementEntry


def _is_catalog_entry(entry: ElementEntry) -> bool:
    return Tag.SERIES_TITLE in entry.categories and len(entry.categories) == 1 and not entry.regex_dict


def _matching_entries(index: dict[str, list[ElementEntry]], word: str, threshold: float | None) -> Iterator[ElementEntry]:
    if word in index:
        yield from index[word]
        return
    if threshold is None:
        return
    candidates = []
    size = len(word)
    for key, entries in index.items():
        other = len(key)
        if 2 * min(size, other) / (size + other) < threshold:
            continue
        ratio = SequenceMatcher(None, word, key).ratio()
        if ratio >= threshold:
            candidates.append((ratio, entries))
    candidates.sort(key=lambda item: item[0], reverse=True)
    for _, entries in candidates:
        yield from entries


class InMemoryWordListProvider(WordListProvider):
    """Provides word lists from an in-memory dictionary."""

    def __init__(self):
        """Initializes the provider with an empty dictionary."""
        self.entries: Dict[str, List[ElementEntry]] = defaultdict(list)
        self._keywords: dict[str, list[ElementEntry]] = defaultdict(list)

    def find(self, normalized_word: str, fuzzy: bool = False, threshold: float = 0.8) -> Iterator[ElementEntry]:
        """Checks if a normalized word exists and return an iterator of it if it does.

        Args:
            normalized_word: The normalized word to check.
            fuzzy: If True, fall back to fuzzy matching when exact match fails.
            threshold: Minimum similarity ratio (0-1) for fuzzy matches.

        Returns:
            An iterator of ElementEntry of the matching normalized word.
        """
        return _matching_entries(self.entries, self.normalize(normalized_word), threshold if fuzzy else None)

    def find_keywords(self, word: str, fuzzy: bool = False, threshold: float = 0.8) -> Iterator[ElementEntry]:
        return _matching_entries(self._keywords, self.normalize(word), threshold if fuzzy else None)

    def add_word(self, entry: ElementEntry) -> None:
        """Adds a new word entry, handling continuations.

        Args:
            entry: The ElementEntry object representing the new word.
        """
        normalized = self.normalize(entry.word)
        self.entries[normalized].append(entry)
        if not _is_catalog_entry(entry):
            self._keywords[normalized].append(entry)


class WordListManager:
    """Manages multiple WordListProvider instances and provides a unified interface."""

    def __init__(self):
        """Initializes the manager with an empty list of providers."""
        self._providers: Dict[str, WordListProvider] = {}

    @classmethod
    def with_defaults(cls) -> 'WordListManager':
        manager = cls()
        provider = InMemoryWordListProvider()
        for entry in DEFAULT_KEYWORD:
            provider.add_word(entry)
        manager.add_provider(DEFAULT_PROVIDER_NAME, provider)
        return manager

    def add_provider(self, name: str, provider: WordListProvider) -> None:
        """Adds a WordListProvider to the manager.

        Args:
            provider: The WordListProvider instance to add.
            name: The name to associate with the provider for later reference
        """
        self._providers[name] = provider

    def get_providers(self) -> List[str]:
        """Returns a list of all registered WordListProviders."""
        return list(self._providers.keys())

    def add_word(self, entry: ElementEntry, provider_name: str) -> None:
        """Adds a new word entry to the specified provider.

        Args:
            entry: The ElementEntry object representing the new word.
            provider_name: The name of the provider to add the word to.
        """
        if provider_name in self._providers:
            self._providers[provider_name].add_word(entry)
        else:
            raise ValueError(f"Provider '{provider_name}' not found.")

    def find_keywords(self, word: str, fuzzy: bool = False, threshold: float = 0.8) -> Iterator[ElementEntry]:
        providers = self._providers.values() if type(self).find is WordListManager.find else (self,)
        for provider in providers:
            if isinstance(provider, InMemoryWordListProvider) and type(provider).find is InMemoryWordListProvider.find:
                yield from provider.find_keywords(word, fuzzy=fuzzy, threshold=threshold)
                continue
            for entry in provider.find(word, fuzzy=fuzzy, threshold=threshold):
                if not _is_catalog_entry(entry):
                    yield entry

    def find(self, normalized_word: str, provider_name: Optional[str] = None, fuzzy: bool = False, threshold: float = 0.8) -> Iterator[ElementEntry]:
        """Checks if a word exists in the specified provider or in all providers.

        Args:
            normalized_word: The normalized form of the word to check.
            provider_name: The name of the provider to check (optional). If None, all providers are checked.

        Yields:
            ElementEntry objects from the specified provider (or all providers) that contain the word.
        """
        if provider_name:
            if provider_name in self._providers:
                yield from self._providers[provider_name].find(normalized_word, fuzzy=fuzzy, threshold=threshold)
            else:
                raise ValueError(f"Provider '{provider_name}' not found.")
        else:
            for provider in self._providers.values():
                yield from provider.find(normalized_word, fuzzy=fuzzy, threshold=threshold)

