import pytest

from aniparse import parse


@pytest.mark.parametrize("name, title", [
    ("Show - 01-12.mkv", "Show"),
    ("009-1 - 01-12.mkv", "009-1"),
])
def test_episode_range_after_series_title(name, title):
    assert parse(name)["series"] == [{
        "title": title,
        "episode": [{"start": {"number": 1}, "end": {"number": 12}}],
    }]


@pytest.mark.parametrize("name, series", [
    ("Title - 3.5 - Arrival.mkv", {"title": "Title", "episode": [{"number": 3.5, "title": "Arrival"}]}),
    ("86 - 01 - Chapter 2.mkv", {"title": "86", "episode": [{"number": 1, "title": "Chapter 2"}]}),
])
def test_episode_and_title_keep_their_numbers(name, series):
    assert parse(name)["series"] == [series]
