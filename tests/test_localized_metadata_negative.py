import pytest

from aniparse import parse


@pytest.mark.parametrize("name, series, release_group", [
    (
        "日本語 - 03.mkv",
        {"title": "日本語", "episode": [{"number": 3}]},
        None,
    ),
    (
        "我的 简体中文 故事 - 01.mkv",
        {"title": "我的 简体中文 故事", "episode": [{"number": 1}]},
        None,
    ),
    (
        "Show - 01 - 日本語.mkv",
        {"title": "Show", "episode": [{"number": 1, "title": "日本語"}]},
        None,
    ),
    (
        "[Group] 作品名 第12話「简体中文」.mkv",
        {"title": "作品名", "episode": [{"number": 12, "title": "简体中文"}]},
        ["Group"],
    ),
    (
        "Show - 03 [日本語 の 歌].mkv",
        {"title": "Show", "episode": [{"number": 3}]},
        ["日本語 の 歌"],
    ),
    (
        "[中文字幕组] Show - 01.mkv",
        {"title": "Show", "episode": [{"number": 1}]},
        ["中文字幕组"],
    ),
])
def test_localized_title_and_group_text_is_preserved(name, series, release_group):
    parsed = parse(name)
    assert parsed["series"] == [series]
    assert parsed.get("release_group") == release_group
    assert "language" not in parsed
    assert "subs_term" not in parsed
    assert "unknown" not in parsed
