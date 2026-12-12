import pytest

from aniparse import parse


@pytest.mark.parametrize("name, groups", [
    ("Title [1080p] Group.mkv", ["Group"]),
    ("Title [1080p]-Group.mkv", ["Group"]),
    ("[Title][1080p]-Group.mkv", ["Title", "Group"]),
    ("[Group] Title [1080p] TailGroup.mkv", ["Group", "TailGroup"]),
])
def test_trailing_group_after_metadata(name, groups):
    assert parse(name)["release_group"] == groups


@pytest.mark.parametrize("name", ["Show [E03].mkv", "Show [E 03].mkv"])
def test_bracketed_episode_number_after_series_title(name):
    metadata = parse(name)
    assert metadata["series"] == [{"title": "Show", "episode": [{"number": 3}]}]
    assert "release_group" not in metadata


def test_leading_episode_like_group_name():
    metadata = parse("[E03] Show.mkv")
    assert metadata["release_group"] == ["E03"]
    assert metadata["series"] == [{"title": "Show"}]


def test_ambiguous_episode_number_stays_in_title():
    assert parse("Beyblade X 55 - Advance.mkv")["series"] == [
        {"title": "Beyblade X 55 - Advance"},
    ]


@pytest.mark.parametrize("name", ["03. Some Show.mkv", "Some Show .03.mkv"])
def test_file_index_with_adjacent_separators(name):
    assert parse(name)["file_index"] == 3


@pytest.mark.parametrize("name, episode", [
    ("Show S01E01a-GROUP.mkv", {"number": 1, "part": "a"}),
    ("Show S01E01a - The Beginning -GROUP.mkv", {"number": 1, "part": "a", "title": "The Beginning"}),
    ("Show S01E01a[1080p]-GROUP.mkv", {"number": 1, "part": "a"}),
    ("Show S01E01b.1080p.WEB-DL-GROUP.mkv", {"number": 1, "part": "b"}),
])
def test_episode_part_preserves_trailing_release_group(name, episode):
    metadata = parse(name)
    assert metadata["release_group"] == ["GROUP"]
    assert metadata["series"] == [{"title": "Show", "season": [{"number": 1}], "episode": [episode]}]


@pytest.mark.parametrize("title", ["Stay-Alive", "All-OUT", "Truth - Lies"])
def test_release_group_detection_preserves_hyphenated_episode_title(title):
    metadata = parse(f"Show - 03 - {title}.mkv")
    assert metadata["series"] == [{"title": "Show", "episode": [{"number": 3, "title": title}]}]
    assert "release_group" not in metadata


def test_release_group_detection_preserves_trailing_audio_codec():
    metadata = parse("Show.S01E02.1080p.WEB-DL.H264-FLAC.mkv")
    assert metadata["audio_term"] == ["FLAC"]
    assert metadata["source"] == ["WEB-DL"]
    assert metadata["video_term"] == ["H264"]
    assert metadata["series"] == [{"title": "Show", "season": [{"number": 1}], "episode": [{"number": 2}]}]
    assert "release_group" not in metadata
