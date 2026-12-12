import json

import pytest

from aniparse import parse


@pytest.mark.parametrize("resolution", [
    "1920x000", "000x000", "000x720", "000p", "0k", "1920×000", "000 × 000", "000 x 720",
])
def test_zero_resolution_preserves_series_and_episode(resolution):
    metadata = parse(f"Show - 03 [{resolution}].mkv")
    assert metadata["series"] == [{"title": "Show", "episode": [{"number": 3}]}]
    assert "video_resolution" not in metadata


def test_spaced_season_and_episode_are_not_a_resolution():
    metadata = parse("Show 2 x 03.mkv")
    assert metadata["series"] == [{"title": "Show", "season": [{"number": 2}], "episode": [{"number": 3}]}]
    assert "video_resolution" not in metadata


def test_invalid_resolution_does_not_hide_valid_resolution():
    metadata = parse("Show - 03 [000x000][1080p].mkv")
    assert metadata["video_resolution"] == [{"video_height": 1080, "scan_method": "p"}]


@pytest.mark.parametrize("filename_pattern", [
    pytest.param("Show - {}.mkv", id="bare-episode"),
    pytest.param("Show {}th Season.mkv", id="season-ordinal"),
    pytest.param("Show 第{}.5話.mkv", id="japanese-decimal-episode"),
    pytest.param("Show - 03 [1280x{}].mkv", id="resolution-height"),
])
def test_long_decimal_inputs_are_json_serializable(filename_pattern):
    name = filename_pattern.format("9" * 5000)
    metadata = parse(name)
    assert metadata["file_name"] == name
    json.dumps(metadata, allow_nan=False)
