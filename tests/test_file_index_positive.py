import pytest

from aniparse import parse


@pytest.mark.parametrize("name, index, groups", [
    ("37 [Ruberia]_Death_Note_-_37v2_[FINAL]_[XviD][6FA7D273].avi", 37, ["Ruberia"]),
    ("24._Death_Note_-_37v2_[FINAL]_[XviD][6FA7D273].avi", 24, None),
])
def test_file_index_with_versioned_episode(name, index, groups):
    metadata = parse(name)
    assert metadata["file_index"] == index
    assert metadata.get("release_group") == groups
    assert metadata["series"] == [
        {"title": "Death Note", "episode": [{"number": 37, "release_version": "2"}]},
    ]
    assert metadata["release_version"] == ["2"]
    assert metadata["file_checksum"] == "6FA7D273"
    assert metadata["video_term"] == ["XviD"]


@pytest.mark.parametrize("name, index, groups, series", [
    ("03. Some Show.mkv", 3, None, {"title": "Some Show"}),
    ("03. [G] Title - 05.mkv", 3, ["G"], {"title": "Title", "episode": [{"number": 5}]}),
    ("01 [Group] Show.mkv", 1, ["Group"], {"title": "Show"}),
    ("37 [Ruberia] Death Note - 40.mkv", 37, ["Ruberia"],
     {"title": "Death Note", "episode": [{"number": 40}]}),
    ("03. 86 - 03.mkv", 3, None, {"title": "86", "episode": [{"number": 3}]}),
    ("03. 05.mkv", 3, None, {"episode": [{"number": 5}]}),
])
def test_file_index_with_series(name, index, groups, series):
    metadata = parse(name)
    assert metadata["file_index"] == index
    assert metadata.get("release_group") == groups
    assert metadata["series"] == [series]


@pytest.mark.parametrize("name, title, groups, series", [
    ("03. 86.mkv", "86", None, {"title": "86"}),
    ("03 [G] Beyblade X 55 - Advance.mkv", "Beyblade X", ["G"],
     {"title": "Beyblade X", "episode": [{"number": 55, "title": "Advance"}]}),
])
def test_file_index_with_known_title(name, title, groups, series):
    metadata = parse(name, titles=[title])
    assert metadata["file_index"] == 3
    assert metadata.get("release_group") == groups
    assert metadata["series"] == [series]
