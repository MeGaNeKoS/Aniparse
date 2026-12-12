import pytest

from aniparse import parse


@pytest.mark.parametrize("name, language", [
    ("Show - 01 [简体中文].mkv", ["简体中文"]),
    ("Show - 01 简体中文.mkv", ["简体中文"]),
    ("Show - 01 [国语].mkv", ["国语"]),
    ("Show - 01 [简体中文][JPN].mkv", ["简体中文", "JPN"]),
    ("Show - 01 [简体中文|CHS].mkv", ["CHS"]),
    ("Show - 01 [日本語][Japanese].mkv", ["Japanese"]),
])
def test_localized_language_on_numbered_episode(name, language):
    parsed = parse(name)
    assert parsed["series"] == [{"title": "Show", "episode": [{"number": 1}]}]
    assert parsed["language"] == language
    assert "subs_term" not in parsed
    assert "release_group" not in parsed
    assert "unknown" not in parsed


@pytest.mark.parametrize("name, series, metadata", [
    (
        "[字幕组] 进击的巨人 - 03 简繁双语 [1080p].mkv",
        {"title": "进击的巨人", "episode": [{"number": 3}]},
        {"language": ["简繁双语"], "release_group": ["字幕组"]},
    ),
    (
        "台湾 - 03 [台粤配][Mandarin].mkv",
        {"title": "台湾", "episode": [{"number": 3}]},
        {"language": ["台粤配", "Mandarin"]},
    ),
    (
        "Show [简繁内封] - 03.mkv",
        {"title": "Show", "episode": [{"number": 3}]},
        {"subs_term": ["简繁内封"]},
    ),
    (
        "Show - 03 - Arrival 繁體中文字幕 [1080p].mkv",
        {"title": "Show", "episode": [{"number": 3, "title": "Arrival"}]},
        {"subs_term": ["繁體中文字幕"]},
    ),
])
def test_localized_metadata_preserves_titles_and_groups(name, series, metadata):
    parsed = parse(name)
    assert parsed["series"] == [series]
    assert {
        field: parsed[field]
        for field in ("language", "subs_term", "release_group", "unknown")
        if field in parsed
    } == metadata
