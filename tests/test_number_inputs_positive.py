import pytest

from aniparse import parse


@pytest.mark.parametrize("name, title", [
    ("[Group] Fate² - 03.mkv", "Fate²"),
    ("Title ① - 03.mkv", "Title ①"),
    ("②. Show - 03.mkv", "②. Show"),
])
def test_nondecimal_numerals_stay_in_the_series_title(name, title):
    assert parse(name)["series"] == [{"title": title, "episode": [{"number": 3}]}]


@pytest.mark.parametrize("digits", ["٠٣", "０３"])
def test_unicode_decimal_digits_form_an_episode_number(digits):
    assert parse(f"Show - {digits}.mkv")["series"] == [{"title": "Show", "episode": [{"number": 3}]}]


@pytest.mark.parametrize("dimensions, resolution", [
    ("1920x1080", {"video_width": 1920, "video_height": 1080}),
    ("720x1280", {"video_width": 720, "video_height": 1280}),
    ("1920×1080", {"video_width": 1920, "video_height": 1080}),
    ("1280 × 720", {"video_width": 1280, "video_height": 720}),
    ("3840×2160", {"video_width": 3840, "video_height": 2160}),
    ("1920 x 1080", {"video_width": 1920, "video_height": 1080}),
    ("１９２０Ｘ１０８０", {"video_width": 1920, "video_height": 1080}),
    ("720×1280", {"video_width": 720, "video_height": 1280}),
    ("1280×720p", {"video_width": 1280, "video_height": 720, "scan_method": "p"}),
])
def test_positive_dimensions_preserve_width_and_height(dimensions, resolution):
    metadata = parse(f"Show - 03 [{dimensions}].mkv")
    assert metadata["video_resolution"] == [resolution]
    assert metadata["series"] == [{"title": "Show", "episode": [{"number": 3}]}]
    assert "year" not in metadata
    assert "unknown" not in metadata
