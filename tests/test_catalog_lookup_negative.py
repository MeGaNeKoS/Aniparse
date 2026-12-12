import pytest

from aniparse import (
    ElementEntry,
    InMemoryWordListProvider,
    ParserConfig,
    Tag,
    WordListManager,
    parse,
)


@pytest.mark.parametrize("fuzzy", [False, True])
@pytest.mark.parametrize("name", [
    "Show - 03 [Naruto].mkv",
    "Show - 03 [Narutoo].mkv",
    "[G] Show - 03 [Naruto].mkv",
    "The Naruto Show - 03.mkv",
    "Narutoo 03 - Arrival.mkv",
])
def test_catalog_title_outside_exact_title_position_preserves_baseline(name, fuzzy):
    catalog = InMemoryWordListProvider()
    catalog.add_word(ElementEntry("Naruto", {Tag.SERIES_TITLE}))
    words = WordListManager.with_defaults()
    words.add_provider("catalog", catalog)
    config = ParserConfig(fuzzy=fuzzy)

    assert parse(name, wordlist_provider=words, config=config) == parse(name, config=config)


def test_catalog_title_before_metadata_and_an_unseparated_episode_preserves_baseline():
    catalog = InMemoryWordListProvider()
    catalog.add_word(ElementEntry("Beyblade X", {Tag.SERIES_TITLE}))
    catalog.add_word(ElementEntry("NovaCodec", {Tag.AUDIO_TERM}))
    words = WordListManager.with_defaults()
    words.add_provider("catalog", catalog)
    name = "Beyblade X [HEVC] 55 - Advance.mkv"

    assert parse(name, wordlist_provider=words, titles=["Beyblade X"]) == parse(name)


@pytest.mark.parametrize("name, prefix, title, season", [
    ("86 - Eighty Six S01E05.mkv", "86", "86 - Eighty Six", 1),
    ("Mob Psycho 100 - The Return S02E05.mkv", "Mob Psycho 100", "Mob Psycho 100 - The Return", 2),
])
def test_numeric_catalog_prefix_preserves_native_long_title(name, prefix, title, season):
    baseline = parse(name)
    metadata = parse(name, titles=[prefix])

    assert metadata["series"] == baseline["series"] == [{
        "title": title,
        "season": [{"number": season}],
        "episode": [{"number": 5}],
    }]
    assert "unknown" not in metadata
