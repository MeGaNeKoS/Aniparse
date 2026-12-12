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


@pytest.mark.parametrize("titles", [None, ["Fate Zero"]], ids=["without-hint", "with-hint"])
def test_fate_zero_ova_preserves_release_metadata(titles):
    name = "[Coalgirls]_Fate_Zero_OVA3.5_(1280x720_Blu-ray_FLAC)_[5F5AD026].mkv"
    metadata = parse(name, titles=titles)
    assert metadata["series"] == [{"title": "Fate Zero", "type": "ova", "episode": [{"number": 3.5}]}]
    assert metadata["release_group"] == ["Coalgirls"]
    assert metadata["audio_term"] == ["FLAC"]


@pytest.mark.parametrize("name, episode_type, episode", [
    ("Show SP 3.5.mkv", "sp", {"number": 3.5}),
    ("Show OVA3v2 - Arrival.mkv", "ova", {"number": 3, "release_version": "2", "title": "Arrival"}),
    ("Show OAD3.mkv", "oad", {"number": 3}),
    ("Show OAV3.5.mkv", "oav", {"number": 3.5}),
    ("Show ONA3.5-4.5.mkv", "ona", {"start": {"number": 3.5}, "end": {"number": 4.5}}),
])
def test_content_marker_with_episode_number(name, episode_type, episode):
    assert parse(name)["series"] == [{"title": "Show", "type": episode_type, "episode": [episode]}]


def test_fractional_ova_preserves_subtitle_suffix():
    metadata = parse("Show OVA3.5v2 - Arrival.en.forced.srt")
    assert metadata["series"] == [{
        "title": "Show",
        "type": "ova",
        "episode": [{"number": 3.5, "release_version": "2", "title": "Arrival"}],
    }]
    assert metadata["file_extension"] == "srt"
    assert metadata["language"] == ["en"]
    assert metadata["subs_term"] == ["forced"]
