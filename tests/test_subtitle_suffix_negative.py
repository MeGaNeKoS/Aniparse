import pytest

from aniparse import ParserConfig, parse


@pytest.mark.parametrize("name, title", [
    ("Show - 03 - Ja.mkv", "Ja"),
    ("Show - 03 - Forced.srt", "Forced"),
    ("Show - 03 - SDH.mkv", "SDH"),
])
def test_subtitle_suffix_leaves_ordinary_episode_titles_intact(name, title):
    parsed = parse(name)
    assert parsed["series"] == [{"title": "Show", "episode": [{"number": 3, "title": title}]}]
    assert "language" not in parsed
    assert "subs_term" not in parsed


@pytest.mark.parametrize("name, title", [
    ("Show.S02E03.ja.mkv", "ja"),
    ("Show.S02E03.zzz.srt", "zzz"),
])
def test_subtitle_suffix_requires_a_subtitle_extension_and_known_label(name, title):
    parsed = parse(name)
    assert parsed["series"] == [{
        "title": "Show", "season": [{"number": 2}], "episode": [{"number": 3, "title": title}],
    }]
    assert "language" not in parsed
    assert "subs_term" not in parsed


def test_subtitle_suffix_requires_default_rules():
    parsed = parse("Show.S02E03.ja.forced.srt", use_default_rules=False)
    assert "language" not in parsed
    assert "subs_term" not in parsed
    assert "release_group" not in parsed


def test_subtitle_flag_as_episode_title_survives_language_suffix():
    parsed = parse("Show - 03 - Forced.en.srt")
    assert parsed["series"] == [{"title": "Show", "episode": [{"number": 3, "title": "Forced"}]}]
    assert parsed["language"] == ["en"]
    assert "subs_term" not in parsed


def test_unknown_subtitle_language_code_does_not_match_fuzzily():
    parsed = parse("Show.S02E03.enx.forced.srt", config=ParserConfig(fuzzy=True))
    assert parsed["series"] == [{
        "title": "Show", "season": [{"number": 2}], "episode": [{"number": 3, "title": "enx"}],
    }]
    assert "language" not in parsed
    assert parsed["subs_term"] == ["forced"]


def test_subtitle_flag_does_not_consume_dotted_video_episode_title():
    parsed = parse("Show - 03 - Arrival.forced.mkv")
    assert parsed["series"] == [{"title": "Show", "episode": [{"number": 3, "title": "Arrival.forced"}]}]
    assert "subs_term" not in parsed
