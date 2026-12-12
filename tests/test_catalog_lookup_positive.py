from collections.abc import Iterator

import pytest

from aniparse import (
    Aniparse,
    ElementEntry,
    InMemoryWordListProvider,
    ParserConfig,
    Tag,
    WordListManager,
    parse,
)


def test_title_provider_matches_manager_and_sees_new_titles():
    catalog = InMemoryWordListProvider()
    catalog.add_word(ElementEntry("Naruto", {Tag.SERIES_TITLE}))
    words = WordListManager.with_defaults()
    words.add_provider("catalog", catalog)
    manager_parser = Aniparse(wordlist_provider=words)
    title_parser = Aniparse(titles=catalog)

    name = "Naruto 03 - Arrival.mkv"
    metadata = manager_parser.parse(name)
    assert metadata == title_parser.parse(name)
    assert metadata["series"] == [{"title": "Naruto", "episode": [{"number": 3, "title": "Arrival"}]}]

    name = "Beyblade X 55 - Advance.mkv"
    before = manager_parser.parse(name)
    catalog.add_word(ElementEntry("Beyblade X", {Tag.SERIES_TITLE}))

    metadata = manager_parser.parse(name)
    assert metadata == title_parser.parse(name)
    assert metadata != before
    assert metadata["series"] == [{"title": "Beyblade X", "episode": [{"number": 55, "title": "Advance"}]}]


@pytest.mark.parametrize("keyword, label, fuzzy", [
    ("NovaCodec", "NovaCodec", False),
    ("Frooblep", "Froobleq", True),
])
def test_keyword_lookup_in_mixed_catalog(keyword, label, fuzzy):
    catalog = InMemoryWordListProvider()
    catalog.add_word(ElementEntry("Naruto", {Tag.SERIES_TITLE}))
    catalog.add_word(ElementEntry(keyword, {Tag.AUDIO_TERM}))
    words = WordListManager.with_defaults()
    words.add_provider("catalog", catalog)

    name = f"Show - 03 [{label}].mkv"
    metadata = parse(name, wordlist_provider=words, config=ParserConfig(fuzzy=fuzzy, fuzzy_threshold=0.8))

    assert metadata["audio_term"] == [label]
    assert metadata["series"] == [{"title": "Show", "episode": [{"number": 3}]}]


@pytest.mark.parametrize("name, title, series", [
    ("English.mkv", "English", {"title": "English"}),
    ("Movie - 03.mkv", "Movie", {"title": "Movie", "episode": [{"number": 3}]}),
    ("[G] Special - 03 [1080p].mkv", "Special", {"title": "Special", "episode": [{"number": 3}]}),
])
def test_exact_title_takes_precedence_over_native_label(name, title, series):
    metadata = parse(name, titles=[title])

    assert metadata["series"] == [series]
    assert "language" not in metadata


def test_provider_lookup_retains_normalized_duplicates_and_ties_at_cutoff():
    provider = InMemoryWordListProvider()
    entries = [ElementEntry(title, {Tag.SERIES_TITLE}) for title in ("cat", "cát", "bat")]
    for entry in entries:
        provider.add_word(entry)

    assert list(provider.find("CAT")) == entries[:2]
    assert list(provider.find("hat", fuzzy=True, threshold=2 / 3)) == entries


class CodecWordListManager(WordListManager):
    def find(
        self,
        normalized_word: str,
        provider_name: str | None = None,
        fuzzy: bool = False,
        threshold: float = 0.8,
    ) -> Iterator[ElementEntry]:
        if normalized_word.casefold() == "datacodec":
            yield ElementEntry("DataCodec", {Tag.AUDIO_TERM})
        yield from super().find(normalized_word, provider_name, fuzzy=fuzzy, threshold=threshold)


def test_keyword_lookup_uses_custom_manager_find():
    words = CodecWordListManager.with_defaults()

    metadata = parse("Show - 03 [DataCodec].mkv", wordlist_provider=words)

    assert metadata["audio_term"] == ["DataCodec"]


@pytest.mark.parametrize("titles, fuzzy", [
    (("86", "86 - Eighty Six"), False),
    (("86 - Eighty Six", "86"), True),
])
def test_long_numeric_title_wins_over_catalog_prefix(titles, fuzzy):
    config = ParserConfig(fuzzy=fuzzy)
    words = WordListManager.with_defaults()
    for title in titles:
        provider = InMemoryWordListProvider()
        provider.add_word(ElementEntry(title, {Tag.SERIES_TITLE}))
        words.add_provider(title, provider)

    name = "86 - Eighty Six S01E05.mkv"
    listed = Aniparse(titles=titles, config=config).parse(name)
    managed = Aniparse(wordlist_provider=words, config=config).parse(name)

    assert listed == managed
    assert listed["series"] == [{
        "title": "86 - Eighty Six",
        "season": [{"number": 1}],
        "episode": [{"number": 5}],
    }]
    assert "unknown" not in listed


@pytest.mark.parametrize("name, title, episode", [
    ("86 - Eighty Six 55 - Arrival.mkv", "86 - Eighty Six", 55),
    ("86 - 03 - Arrival.mkv", "86", 3),
])
def test_numeric_catalog_title_keeps_episode_boundaries(name, title, episode):
    metadata = Aniparse(titles=["86", "86 - Eighty Six"]).parse(name)

    assert metadata["series"] == [{"title": title, "episode": [{"number": episode, "title": "Arrival"}]}]
    assert "unknown" not in metadata
