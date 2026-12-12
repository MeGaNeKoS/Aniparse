import pytest

from aniparse import ParserConfig, parse


@pytest.mark.parametrize("name, title, season, version", [
    ("Show - 03 - The End.mkv", "The End", None, None),
    ("Show - 03 - The Final Battle.mkv", "The Final Battle", None, None),
    ("Show - 03 - End of Days.mkv", "End of Days", None, None),
    ("Show - 03 - My English Class.mkv", "My English Class", None, None),
    ("Show - 03v2 - The End.mkv", "The End", None, "2"),
    ("Show.S02E03.The.End.mkv", "The End", 2, None),
])
def test_episode_title_preserves_words_used_as_metadata(name, title, season, version):
    metadata = parse(name)
    episode = {"number": 3, "title": title}
    series = {"title": "Show", "episode": [episode]}
    if season is not None:
        series["season"] = [{"number": season}]
    if version is not None:
        episode["release_version"] = version

    assert metadata["series"] == [series]
    assert "release_information" not in metadata
    assert "language" not in metadata


def test_episode_title_and_bracketed_marker_survive_subtitle_suffix():
    metadata = parse("Show S01E03 - The End [END].en.forced.srt")

    assert metadata["series"] == [{
        "title": "Show", "season": [{"number": 1}],
        "episode": [{"number": 3, "title": "The End"}],
    }]
    assert metadata["release_information"] == ["END"]
    assert metadata["language"] == ["en"]
    assert metadata["subs_term"] == ["forced"]


def test_episode_title_survives_fuzzy_language_keyword_match():
    metadata = parse("Show - 03 - enx.forced.srt", config=ParserConfig(fuzzy=True))

    assert metadata["series"] == [{"title": "Show", "episode": [{"number": 3, "title": "enx"}]}]
    assert metadata["subs_term"] == ["forced"]
    assert "language" not in metadata


@pytest.mark.parametrize("title", [
    "Sugar & Spice",
    "Chapter 2 & 3",
    "Chapter 2+3",
    "Chapters 2~3",
    "Chapter 2 of 3",
])
def test_episode_title_preserves_connectors_and_numbers(title):
    metadata = parse(f"Show - 01 - {title}.mkv")

    assert metadata["series"] == [{"title": "Show", "episode": [{"number": 1, "title": title}]}]
    assert "release_group" not in metadata
    assert "unknown" not in metadata


def test_episode_title_with_number_span_preserves_release_group():
    metadata = parse("Show S01E01 - Chapter 2-3 -GROUP.mkv")

    assert metadata["series"] == [{
        "title": "Show", "season": [{"number": 1}],
        "episode": [{"number": 1, "title": "Chapter 2-3"}],
    }]
    assert metadata["release_group"] == ["GROUP"]
    assert "unknown" not in metadata


def test_episode_title_with_number_pair_preserves_version_and_subtitle_suffix():
    metadata = parse("Show - 01v2 - Chapter 2 & 3.en.forced.srt")

    assert metadata["series"] == [{
        "title": "Show", "episode": [{"number": 1, "release_version": "2", "title": "Chapter 2 & 3"}],
    }]
    assert metadata["language"] == ["en"]
    assert metadata["subs_term"] == ["forced"]
    assert "release_group" not in metadata
    assert "unknown" not in metadata
