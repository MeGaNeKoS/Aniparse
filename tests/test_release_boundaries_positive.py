import pytest

from aniparse import parse


@pytest.mark.parametrize("name, group", [
    ("[E] Title.mkv", "E"),
    ("[A] Title.mkv", "A"),
    ("[Group] Title.mkv", "Group"),
    ("[Group]Title.mkv", "Group"),
    ("[Group][720p] Title.mkv", "Group"),
])
def test_leading_brackets_leave_room_for_series_title(name, group):
    metadata = parse(name)
    assert metadata["release_group"] == [group]
    assert metadata["series"] == [{"title": "Title"}]


@pytest.mark.parametrize("name, title, episode, group", [
    ("One Piece 03.mkv", "One Piece", 3, None),
    ("[Group] One Piece 03.mkv", "One Piece", 3, "Group"),
    ("[Group] Show 03.mkv", "Show", 3, "Group"),
    ("[E] Show 03.mkv", "Show", 3, "E"),
    ("Beyblade X 55.mkv", "Beyblade X", 55, None),
    ("[HnY] Beyblade X 55.mkv", "Beyblade X", 55, "HnY"),
    ("[HnY] [E03] Show.mkv", "Show", 3, "HnY"),
])
def test_episode_number_with_series_title(name, title, episode, group):
    metadata = parse(name)
    assert metadata["series"] == [{"title": title, "episode": [{"number": episode}]}]
    assert metadata.get("release_group") == ([group] if group else None)
    assert "file_index" not in metadata


@pytest.mark.parametrize("name, season, part, title", [
    ("Show S01E01a - The Beginning.mkv", 1, "a", "The Beginning"),
    ("Show.S01E01a.The.Beginning.mkv", 1, "a", "The Beginning"),
    ("Show_S01E01a_The_Beginning.mkv", 1, "a", "The Beginning"),
    ("Show - 01c - Arrival.mkv", None, "c", "Arrival"),
])
def test_episode_part_preserves_episode_title(name, season, part, title):
    metadata = parse(name)
    series = {"title": "Show", "episode": [{"number": 1, "part": part, "title": title}]}
    if season is not None:
        series["season"] = [{"number": season}]
    assert metadata["series"] == [series]
    assert "release_group" not in metadata
    assert "unknown" not in metadata


@pytest.mark.parametrize("name, group, season, episode, extra", [
    ("Show.S02E03.1080p.WEB-DL.H.264-RipTeam.mkv", "RipTeam", 2, {"number": 3},
     {"source": ["WEB-DL"], "video_term": ["H.264"]}),
    ("Show S01E01a-RipTeam.en.forced.srt", "RipTeam", 1, {"number": 1, "part": "a"},
     {"language": ["en"], "subs_term": ["forced"]}),
    ("Show - 03 [1080p]-SubsPlease.mkv", "SubsPlease", None, {"number": 3}, {}),
    ("Show S02E03 - The End -GROUP.mkv", "GROUP", 2, {"number": 3, "title": "The End"}, {}),
    ("Show - 03 - A Beginning -GROUP.en.srt", "GROUP", None, {"number": 3, "title": "A Beginning"},
     {"language": ["en"]}),
])
def test_trailing_group_stays_separate_from_metadata(name, group, season, episode, extra):
    metadata = parse(name)
    series = {"title": "Show", "episode": [episode]}
    if season is not None:
        series["season"] = [{"number": season}]
    assert metadata["series"] == [series]
    assert metadata["release_group"] == [group]
    assert {key: metadata[key] for key in ("source", "video_term", "language", "subs_term") if key in metadata} == extra
    assert "unknown" not in metadata
