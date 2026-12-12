import pytest

from aniparse import parse


@pytest.mark.parametrize("name, corrected, group, title", [
    ("[Judas[ Heavy Object - NCED 01.mkv", "[Judas] Heavy Object - NCED 01.mkv",
     "Judas", "Heavy Object"),
    ("[[Zero-Raws] Shingeki no Kyojin - 05 (MBS 1280x720 x264 AAC).mp4",
     "[Zero-Raws] Shingeki no Kyojin - 05 (MBS 1280x720 x264 AAC).mp4",
     "Zero-Raws", "Shingeki no Kyojin"),
])
def test_recovered_group_matches_correctly_formed_filename(name, corrected, group, title):
    metadata = parse(name)
    corrected_metadata = parse(corrected)
    assert metadata.pop("file_name") == name
    assert corrected_metadata.pop("file_name") == corrected
    metadata.pop("_confidence")
    corrected_metadata.pop("_confidence")
    assert metadata == corrected_metadata
    assert metadata["release_group"] == [group]
    assert metadata["series"][0]["title"] == title


@pytest.mark.parametrize("name, group, title, episode", [
    ("[Group[ Show - 01 [1080p].mkv", "Group", "Show", 1),
    ("[[Group]Show - 03.mkv", "Group", "Show", 3),
    ("[Group [Sub]] Show - 01.mkv", "Group [Sub]", "Show", 1),
    ("[[Group]] Show - 03.mkv", "[Group]", "Show", 3),
    ("[G][This Is A [Long] Series Title] - 01.mkv", "G", "This Is A [Long] Series Title", 1),
])
def test_bracket_groups_preserve_series_title(name, group, title, episode):
    metadata = parse(name)
    assert metadata["file_name"] == name
    assert metadata["release_group"] == [group]
    assert metadata["series"] == [{"title": title, "episode": [{"number": episode}]}]


def test_adjacent_audio_and_language_brackets():
    metadata = parse("Show - 03 [DTSFLAC][日本語].mkv")
    assert metadata["audio_term"] == ["DTS", "FLAC"]
    assert metadata["language"] == ["日本語"]
    assert metadata["series"] == [{"title": "Show", "episode": [{"number": 3}]}]
    assert "release_group" not in metadata


def test_recovered_group_preserves_known_title_and_versioned_episode():
    name = "[[HnY] Beyblade X 55 - Advance Bey Time Shift v4.mkv"
    metadata = parse(name, titles=["Beyblade X"])
    assert metadata["file_name"] == name
    assert metadata["release_group"] == ["HnY"]
    assert metadata["series"] == [{
        "title": "Beyblade X",
        "episode": [{"number": 55, "title": "Advance Bey Time Shift", "release_version": "4"}],
    }]
