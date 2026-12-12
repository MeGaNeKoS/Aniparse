import pytest

from aniparse import parse


@pytest.mark.parametrize("name, episode, marker", [
    ("Show - 25 End [1080p].mkv", {"number": 25}, "End"),
    ("Show - 03 - Story END.mkv", {"number": 3, "title": "Story"}, "END"),
    ("Show - 03 - [End].mkv", {"number": 3}, "End"),
    ("Show - 03 - Last Stop [FINAL].mkv", {"number": 3, "title": "Last Stop"}, "FINAL"),
])
def test_release_marker_stays_separate_from_episode_title(name, episode, marker):
    metadata = parse(name)

    assert metadata["series"] == [{"title": "Show", "episode": [episode]}]
    assert metadata["release_information"] == [marker]


def test_language_and_dub_metadata_do_not_become_episode_title():
    metadata = parse("Show S02E03 - English Dub.mkv")

    assert metadata["series"] == [{"title": "Show", "season": [{"number": 2}], "episode": [{"number": 3}]}]
    assert metadata["language"] == ["English"]
    assert metadata["subs_term"] == ["Dub"]


def test_bracketed_language_stays_separate_from_episode_title():
    metadata = parse("Show - 03 - The Finale [English].mkv")

    assert metadata["series"] == [{"title": "Show", "episode": [{"number": 3, "title": "The Finale"}]}]
    assert metadata["language"] == ["English"]


@pytest.mark.parametrize("suffix, field, expected", [
    ("1920x1080", "video_resolution", [{"video_height": 1080, "video_width": 1920}]),
    ("AAC 5.1", "audio_term", ["AAC", "5.1"]),
    ("x265 10bit", "video_term", ["x265", "10bit"]),
])
def test_media_values_stay_separate_from_episode_title(suffix, field, expected):
    metadata = parse(f"Show - 01 - Arrival {suffix}.mkv")

    assert metadata["series"] == [{"title": "Show", "episode": [{"number": 1, "title": "Arrival"}]}]
    assert metadata[field] == expected
    assert "release_group" not in metadata
    assert "unknown" not in metadata


def test_range_before_title_text_preserves_both_episode_endpoints():
    metadata = parse("Show - 01-02 - Arrival.mkv")

    series, = metadata["series"]
    span, = series["episode"]
    assert series["title"] == "Show"
    assert span["start"]["number"] == 1
    assert span["end"]["number"] == 2
