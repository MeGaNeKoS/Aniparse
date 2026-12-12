import pytest

from aniparse import ParserConfig, parse


@pytest.mark.parametrize("sequence, episodes", [
    ("01 & 03", [{"number": 1}, {"number": 3}]),
    ("01v2 & 03", [{"number": 1, "release_version": "2"}, {"number": 3}]),
    ("01 & 03 & 04", [{"number": 1}, {"number": 3}, {"number": 4}]),
    ("01〜03", [{"start": {"number": 1}, "end": {"number": 3}}]),
    ("01～03", [{"start": {"number": 1}, "end": {"number": 3}}]),
    ("01–03", [{"start": {"number": 1}, "end": {"number": 3}}]),
    ("01.5~03.5", [{"start": {"number": 1.5}, "end": {"number": 3.5}}]),
])
def test_bare_episode_operators(sequence, episodes):
    metadata = parse(f"Show - {sequence}.mkv")
    assert metadata["series"] == [{"title": "Show", "episode": episodes}]
    assert "file_index" not in metadata
    assert "unknown" not in metadata


def test_tilde_range_with_explicit_season_and_episode():
    metadata = parse("Show S01E01~E03.mkv")
    assert metadata["series"] == [{
        "title": "Show",
        "season": [{"number": 1}],
        "episode": [{"start": {"number": 1}, "end": {"number": 3}}],
    }]
    assert "file_index" not in metadata
    assert "unknown" not in metadata


@pytest.mark.parametrize("sequence, episodes", [
    ("01 Sur 12", [{"number": 1, "total": 12}]),
    ("01:03", [{"start": {"number": 1}, "end": {"number": 3}}]),
    ("01 Et 03", [{"number": 1}, {"number": 3}]),
])
def test_configured_episode_operators(sequence, episodes):
    config = ParserConfig(range_total={"SUR"}, range_separator={":"}, range_connectors={"ET"})
    metadata = parse(f"Show - {sequence}.mkv", config=config)
    assert metadata["series"] == [{"title": "Show", "episode": episodes}]
    assert "file_index" not in metadata
    assert "unknown" not in metadata
