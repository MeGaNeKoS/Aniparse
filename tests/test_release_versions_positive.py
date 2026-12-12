import pytest

from aniparse import parse


@pytest.mark.parametrize("sequence, episode_range, versions", [
    (
        "01v2-03v3",
        {"start": {"number": 1, "release_version": "2"}, "end": {"number": 3, "release_version": "3"}},
        ["2", "3"],
    ),
    (
        "01v2-03v2",
        {"start": {"number": 1, "release_version": "2"}, "end": {"number": 3, "release_version": "2"}},
        ["2", "2"],
    ),
    (
        "01v0-02v4",
        {"start": {"number": 1, "release_version": "0"}, "end": {"number": 2, "release_version": "4"}},
        ["0", "4"],
    ),
    (
        "01.5v2-03.5v3",
        {"start": {"number": 1.5, "release_version": "2"}, "end": {"number": 3.5, "release_version": "3"}},
        ["2", "3"],
    ),
])
def test_release_versions_follow_episode_range_endpoints(sequence, episode_range, versions):
    metadata = parse(f"Show - {sequence}.mkv")
    assert metadata["series"] == [{"title": "Show", "episode": [episode_range]}]
    assert metadata["release_version"] == versions


@pytest.mark.parametrize("name, sequences, versions", [
    ("Show - 01v2+03v3.mkv", {
        "episode": [{"number": 1, "release_version": "2"}, {"number": 3, "release_version": "3"}],
    }, ["2", "3"]),
    ("Show - 01v2 (02v3).mkv", {
        "episode": [{
            "number": 1,
            "release_version": "2",
            "alternative": [{"number": 2, "release_version": "3"}],
        }],
    }, ["2", "3"]),
    ("Show S01v2E03v4.mkv", {
        "season": [{"number": 1, "release_version": "2"}],
        "episode": [{"number": 3, "release_version": "4"}],
    }, ["2", "4"]),
    ("Show Vol.1v2-2v3.mkv", {
        "volume": [{
            "start": {"number": 1, "release_version": "2"},
            "end": {"number": 2, "release_version": "3"},
        }],
    }, ["2", "3"]),
    ("Show v2 - 01.mkv", {"episode": [{"number": 1, "release_version": "2"}]}, ["2"]),
    ("Show - 01 v2 v3.mkv", {"episode": [{"number": 1, "release_version": "2, 3"}]}, ["2", "3"]),
])
def test_release_versions_follow_their_sequence(name, sequences, versions):
    metadata = parse(name)
    assert metadata["series"] == [{"title": "Show", **sequences}]
    assert metadata["release_version"] == versions


@pytest.mark.parametrize("sequence", ["01v2 of 12", "01 of 12v2"])
def test_release_version_and_episode_total_are_both_preserved(sequence):
    metadata = parse(f"Show - {sequence}.mkv")
    assert metadata["series"] == [{
        "title": "Show",
        "episode": [{"number": 1, "total": 12, "release_version": "2"}],
    }]
    assert metadata["release_version"] == ["2"]
