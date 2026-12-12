import pytest

from aniparse import parse


@pytest.mark.parametrize("marker, number", [
    ("第03話", 3),
    ("第 03 話", 3),
    ("第０３話", 3),
    ("第03话", 3),
    ("第〇三話", 3),
    ("第零話", 0),
    ("第十話", 10),
    ("第十三話", 13),
    ("第百二十三話", 123),
    ("第二千二十四話", 2024),
    ("第12.5話", 12.5),
    ("第１２．５話", 12.5),
    ("第720話", 720),
    ("第1080話", 1080),
    ("第2024話", 2024),
])
def test_explicit_episode_number(marker, number):
    name = f"進撃の巨人{marker}.mkv"
    metadata = parse(name)
    assert metadata["file_name"] == name
    assert metadata["series"] == [{"title": "進撃の巨人", "episode": [{"number": number}]}]
    assert "unknown" not in metadata
    assert "video_resolution" not in metadata
    assert "audio_term" not in metadata


@pytest.mark.parametrize("name", [
    "進撃の巨人 第3話 旅立ち.mkv",
    "進撃の巨人　第３話　旅立ち.mkv",
    "進撃の巨人 第 03 話「旅立ち」.mkv",
    "進撃の巨人 第03話『旅立ち』.mkv",
    "進撃の巨人 第3話（旅立ち）.mkv",
    "進撃の巨人 [ 第03話 ] - 旅立ち.mkv",
    "進撃の巨人【第03話】「旅立ち」.mkv",
    "「進撃の巨人」第３話「旅立ち」.mkv",
    "進撃の巨人.第03話.-.旅立ち.mkv",
    "進撃の巨人_第03話_-_旅立ち.mkv",
])
def test_episode_title(name):
    metadata = parse(name)
    assert metadata["series"] == [{"title": "進撃の巨人", "episode": [{"number": 3, "title": "旅立ち"}]}]
    assert "release_group" not in metadata
    assert "unknown" not in metadata


@pytest.mark.parametrize("marker", [
    "第01-12話", "第1話～第12話", "第 １ ～ 第 １２ 話",
    "第一〜第十二話", "第1話 - 第12話", "第1話〜第12話",
])
def test_episode_range(marker):
    metadata = parse(f"進撃の巨人 {marker}.mkv")
    assert metadata["series"] == [{
        "title": "進撃の巨人",
        "episode": [{"start": {"number": 1}, "end": {"number": 12}}],
    }]
    assert "unknown" not in metadata


@pytest.mark.parametrize("name, group", [
    ("[字幕组] 進撃の巨人 第03話 [1080p].mkv", "字幕组"),
    ("【字幕組】進撃の巨人【第03話】【1080p】.mkv", "字幕組"),
])
def test_release_group_around_marker(name, group):
    metadata = parse(name)
    assert metadata["release_group"] == [group]
    assert metadata["series"] == [{"title": "進撃の巨人", "episode": [{"number": 3}]}]
    assert metadata["video_resolution"] == [{"video_height": 1080, "scan_method": "p"}]


def test_version_and_season_metadata():
    name = "[字幕組] 進撃の巨人 S02 第03話v2「旅立ち」 [1080p] [ABCDEF12].mkv"
    metadata = parse(name)
    assert metadata["series"] == [{
        "title": "進撃の巨人",
        "season": [{"number": 2}],
        "episode": [{"number": 3, "title": "旅立ち", "release_version": "2"}],
    }]
    assert metadata["release_version"] == ["2"]
    assert metadata["file_checksum"] == "ABCDEF12"
    assert metadata["release_group"] == ["字幕組"]
    assert metadata["video_resolution"] == [{"video_height": 1080, "scan_method": "p"}]
