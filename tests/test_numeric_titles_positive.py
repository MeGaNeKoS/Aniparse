import pytest

from aniparse import parse


@pytest.mark.parametrize("name, title", [
    ("86 - 03 - Arrival.mkv", "86"),
    ("009-1 - 03 - Arrival.mkv", "009-1"),
    ("No.6 - 03 - Arrival.mkv", "No.6"),
    ("R2 - 03 - Arrival.mkv", "R2"),
])
def test_numeric_series_with_episode_title(name, title):
    assert parse(name)["series"] == [{"title": title, "episode": [{"number": 3, "title": "Arrival"}]}]


def test_hyphenated_numeric_series_without_episode_title():
    assert parse("009-1 - 03.mkv")["series"] == [{"title": "009-1", "episode": [{"number": 3}]}]


@pytest.mark.parametrize("name, series", [
    (
        "Mob.Psycho.100.S02E03.mkv",
        {"title": "Mob Psycho 100", "season": [{"number": 2}], "episode": [{"number": 3}]},
    ),
    ("86.S01E04.mkv", {"title": "86", "season": [{"number": 1}], "episode": [{"number": 4}]}),
    ("009-1.S01E02.mkv", {"title": "009-1", "season": [{"number": 1}], "episode": [{"number": 2}]}),
])
def test_numeric_series_with_season_and_episode(name, series):
    assert parse(name)["series"] == [series]
