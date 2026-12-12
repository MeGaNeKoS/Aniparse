import pytest

from aniparse import parse


@pytest.mark.parametrize("name, series", [
    ("Show - 12.5.mkv", {"title": "Show", "episode": [{"number": 12.5}]}),
    ("Show - 7.5.mkv", {"title": "Show", "episode": [{"number": 7.5}]}),
    ("Show - 03.25.mkv", {"title": "Show", "episode": [{"number": 3.25}]}),
    ("Show - 00.5.mkv", {"title": "Show", "episode": [{"number": 0.5}]}),
    (
        "Show - 12.5v2 - Arrival.mkv",
        {"title": "Show", "episode": [{"number": 12.5, "release_version": "2", "title": "Arrival"}]},
    ),
    (
        "Show.S02E12.5.1080p.mkv",
        {"title": "Show", "season": [{"number": 2}], "episode": [{"number": 12.5}]},
    ),
    (
        "Show S02E12.5-13.5 [1080p].mkv",
        {
            "title": "Show",
            "season": [{"number": 2}],
            "episode": [{"start": {"number": 12.5}, "end": {"number": 13.5}}],
        },
    ),
    ("Show E5.1.mkv", {"title": "Show", "episode": [{"number": 5.1}]}),
])
def test_fractional_episode_markers(name, series):
    metadata = parse(name)
    assert metadata["series"] == [series]
    assert "file_index" not in metadata
    assert "audio_term" not in metadata
    assert "unknown" not in metadata


@pytest.mark.parametrize("name, series", [
    (
        "Beyblade X 55.5 - Advance.mkv",
        {"title": "Beyblade X", "episode": [{"number": 55.5, "title": "Advance"}]},
    ),
    (
        "Beyblade.X.55.5.-.Advance.mkv",
        {"title": "Beyblade X", "episode": [{"number": 55.5, "title": "Advance"}]},
    ),
    (
        "Mob Psycho 100 02.5 - Hello.mkv",
        {"title": "Mob Psycho 100", "episode": [{"number": 2.5, "title": "Hello"}]},
    ),
    (
        "Evangelion 2.0 04.5 - Arrival.mkv",
        {"title": "Evangelion 2.0", "episode": [{"number": 4.5, "title": "Arrival"}]},
    ),
])
def test_fractional_episode_after_known_title(name, series):
    metadata = parse(name, titles=[series["title"]])
    assert metadata["series"] == [series]
    assert "file_index" not in metadata
    assert "audio_term" not in metadata
    assert "unknown" not in metadata
