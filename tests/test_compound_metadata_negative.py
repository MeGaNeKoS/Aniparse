import pytest

from aniparse import parse


@pytest.mark.parametrize("name, series, metadata", [
    (
        "One Piece 1x264 [x264].mkv",
        {"title": "One Piece", "season": [{"number": 1}], "episode": [{"number": 264}]},
        {"video_term": ["x264"]},
    ),
    (
        "One Piece 2x265 - Arrival.mkv",
        {"title": "One Piece", "season": [{"number": 2}], "episode": [{"number": 265, "title": "Arrival"}]},
        {},
    ),
    (
        "Show - 03 [1920x264].mkv",
        {"title": "Show", "episode": [{"number": 3}]},
        {"video_resolution": [{"video_height": 264, "video_width": 1920}]},
    ),
    (
        "[XviDesign] Show - 03.mkv",
        {"title": "Show", "episode": [{"number": 3}]},
        {"release_group": ["XviDesign"]},
    ),
    (
        "[AACxFiles] Show - 03.mkv",
        {"title": "Show", "episode": [{"number": 3}]},
        {"release_group": ["AACxFiles"]},
    ),
    (
        "[DDP] Show - 03.mkv",
        {"title": "Show", "episode": [{"number": 3}]},
        {"release_group": ["DDP"]},
    ),
    ("Show - 03 - DDP.mkv", {"title": "Show", "episode": [{"number": 3, "title": "DDP"}]}, {}),
    ("DDP 5.1 - 03.mkv", {"title": "DDP 5.1", "episode": [{"number": 3}]}, {}),
    ("MyHeroAcademia - 03.mkv", {"title": "MyHeroAcademia", "episode": [{"number": 3}]}, {}),
])
def test_compound_metadata_preserves_episode_markers_dimensions_and_words(name, series, metadata):
    parsed = parse(name)
    parsed.pop("_confidence")
    assert parsed == {
        "file_name": name,
        "file_extension": "mkv",
        "series": [series],
        **metadata,
    }
