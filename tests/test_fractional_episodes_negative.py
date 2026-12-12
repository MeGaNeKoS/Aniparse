import pytest

from aniparse import parse


@pytest.mark.parametrize("name, series", [
    ("Show - 01 - Chapter 12.5.mkv", {"title": "Show", "episode": [{"number": 1, "title": "Chapter 12.5"}]}),
    ("Show - 12.5 - Chapter 1.5.mkv", {"title": "Show", "episode": [{"number": 12.5, "title": "Chapter 1.5"}]}),
    ("Evangelion 2.0 - 03.mkv", {"title": "Evangelion 2.0", "episode": [{"number": 3}]}),
    ("Memories Off 3.5 - 04.mkv", {"title": "Memories Off 3.5", "episode": [{"number": 4}]}),
])
def test_decimals_stay_in_their_titles(name, series):
    assert parse(name)["series"] == [series]


@pytest.mark.parametrize("audio_tag, audio_terms", [
    ("AAC 5.1", ["AAC", "5.1"]),
    ("5.1+2.0", ["5.1", "2.0"]),
    ("AAC 7.1.4", ["AAC", "7.1.4"]),
])
def test_decimal_audio_channels_stay_in_audio_metadata(audio_tag, audio_terms):
    metadata = parse(f"Show - 03 [{audio_tag}].mkv")
    assert metadata["series"] == [{"title": "Show", "episode": [{"number": 3}]}]
    assert metadata["audio_term"] == audio_terms


@pytest.mark.parametrize("name", [
    "Beyblade X More 55.5 - Advance.mkv",
    "Beyblade X [HEVC] 55.5 - Advance.mkv",
    "Beyblade X 55 5 - Advance.mkv",
    "Beyblade X 55.5.6 - Advance.mkv",
])
def test_title_hint_does_not_force_fractional_episode(name):
    assert parse(name, titles=["Beyblade X"]) == parse(name)


@pytest.mark.parametrize("name, series", [
    ("Show Overture 3.5 - 04.mkv", {"title": "Show Overture 3.5", "episode": [{"number": 4}]}),
    ("Show OVA3.5 - 04.mkv", {"title": "Show OVA3.5", "episode": [{"number": 4}]}),
    ("Show OVA3D.mkv", {"title": "Show OVA3D"}),
    ("Show OVA3.5D.mkv", {"title": "Show OVA3.5D"}),
    ("Show OVA3v.mkv", {"title": "Show OVA3v"}),
])
def test_content_marker_like_text_stays_in_series_title(name, series):
    assert parse(name)["series"] == [series]


@pytest.mark.parametrize("name, series, field, terms", [
    ("Show OVA 5.1.mkv", {"title": "Show OVA"}, "audio_term", ["5.1"]),
    ("Show - 03 [SP].mkv", {"title": "Show", "episode": [{"number": 3}]}, "language", ["SP"]),
])
def test_audio_and_language_tags_stay_at_file_level(name, series, field, terms):
    metadata = parse(name)
    assert metadata["series"] == [series]
    assert metadata[field] == terms


def test_content_marker_like_text_in_explicit_catalog_title():
    title = "Fate Zero OVA3.5"
    assert parse(f"{title}.mkv", titles=[title])["series"] == [{"title": title}]
