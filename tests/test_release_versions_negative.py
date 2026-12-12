import pytest

from aniparse import parse


@pytest.mark.parametrize("sequence, episode_range, versions", [
    ("01v2-04", {"start": {"number": 1, "release_version": "2"}, "end": {"number": 4}}, ["2"]),
    ("01-04v3", {"start": {"number": 1}, "end": {"number": 4, "release_version": "3"}}, ["3"]),
])
def test_release_version_stays_off_the_unversioned_endpoint(sequence, episode_range, versions):
    metadata = parse(f"Show - {sequence}.mkv")
    assert metadata["series"] == [{"title": "Show", "episode": [episode_range]}]
    assert metadata["release_version"] == versions


@pytest.mark.parametrize("sequence, sequences, versions", [
    ("01 [02] v4", {
        "episode": [{"number": 1, "release_version": "4", "alternative": [{"number": 2}]}],
    }, ["4"]),
    ("01 [NCOPv2]", {
        "episode": [{"number": 1}],
        "content_type": [{"release_version": "2", "identifier": "NCOP"}],
    }, ["2"]),
    ("01 [Vol. 2v4]", {
        "episode": [{"number": 1}],
        "volume": [{"number": 2, "release_version": "4"}],
    }, ["4"]),
])
def test_release_version_stays_off_the_unversioned_sibling(sequence, sequences, versions):
    metadata = parse(f"Show - {sequence}.mkv")
    assert metadata["series"] == [{"title": "Show", **sequences}]
    assert metadata["release_version"] == versions
