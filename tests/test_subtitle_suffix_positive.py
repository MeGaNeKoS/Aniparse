import re

import pytest

from aniparse import PossibilityRule, ScoreRule, Tag, parse


@pytest.mark.parametrize("suffix, language, subs_term", [
    ("en.forced.srt", ["en"], ["forced"]),
    ("ja.srt", ["ja"], None),
    ("ja.ass", ["ja"], None),
    ("en-US.SDH.srt", ["en-US"], ["SDH"]),
    ("zh-Hans.ass", ["zh-Hans"], None),
    ("zh-Hant.ass", ["zh-Hant"], None),
    ("JA-JP.forced.sdh.vtt", ["JA-JP"], ["forced", "sdh"]),
    ("es-419.ass", ["es-419"], None),
    ("zh-Hant-TW.cc.srt", ["zh-Hant-TW"], ["cc"]),
    ("ko-KR.forced.srt", ["ko-KR"], ["forced"]),
    ("fr.forced.ttml", ["fr"], ["forced"]),
])
def test_subtitle_suffix_on_numbered_episode(suffix, language, subs_term):
    parsed = parse(f"Show.S02E03.{suffix}")
    assert parsed["series"] == [{
        "title": "Show", "season": [{"number": 2}], "episode": [{"number": 3}],
    }]
    assert parsed["file_extension"] == suffix.rsplit(".", 1)[-1]
    assert parsed["language"] == language
    assert parsed.get("subs_term") == subs_term
    assert "release_group" not in parsed
    assert "unknown" not in parsed


@pytest.mark.parametrize("name, series", [
    ("Show.ja.srt", {"title": "Show"}),
    ("Show - 03 [日本語].ja.srt", {"title": "Show", "episode": [{"number": 3}]}),
])
def test_japanese_subtitle_suffix_has_one_language(name, series):
    parsed = parse(name)
    assert parsed["series"] == [series]
    assert parsed["language"] == ["ja"]
    assert "subs_term" not in parsed
    assert "release_group" not in parsed
    assert "unknown" not in parsed


def test_subtitle_suffix_preserves_episode_title_and_release_group():
    parsed = parse("[Group] Show - 03 - Arrival.en.forced.srt")
    assert parsed["series"] == [{"title": "Show", "episode": [{"number": 3, "title": "Arrival"}]}]
    assert parsed["release_group"] == ["Group"]
    assert parsed["language"] == ["en"]
    assert parsed["subs_term"] == ["forced"]
    assert "unknown" not in parsed


@pytest.mark.parametrize("suffix, language, subs_term", [
    ("en.forced.srt", ["en"], ["forced"]),
    ("ja.sdh.ass", ["ja"], ["sdh"]),
    ("en-US.srt", ["en-US"], None),
])
def test_subtitle_suffix_keeps_bare_episode_in_season_folder(suffix, language, subs_term):
    parsed = parse(path=f"Show/Season 2/03.{suffix}")
    assert parsed["series"] == [{"title": "Show", "season": [{"number": 2}], "episode": [{"number": 3}]}]
    assert parsed["language"] == language
    assert parsed.get("subs_term") == subs_term
    assert "file_index" not in parsed


@pytest.mark.parametrize("stem, options, series", [
    (
        "[KLF]_D.Gray-man_04V2",
        {},
        {"title": "D.Gray-man", "episode": [{"number": 4, "release_version": "2"}]},
    ),
    (
        "[KLF]_D.Gray-man_04V2",
        {"titles": ["D.Gray-man"]},
        {"title": "D.Gray-man", "episode": [{"number": 4, "release_version": "2"}]},
    ),
    (
        "[Ruri]No.6 01 [720p][H264][A956075C]",
        {},
        {"title": "No.6", "episode": [{"number": 1}]},
    ),
    (
        "[a4e]R.O.D_the_TV_01[divx5.2.1]",
        {},
        {"title": "R.O.D the TV", "episode": [{"number": 1}]},
    ),
    (
        "Show S01E01a-GROUP",
        {},
        {"title": "Show", "season": [{"number": 1}], "episode": [{"number": 1, "part": "a"}]},
    ),
    (
        "Show - 03 [720p,BluRay,x264]_-_THORA",
        {},
        {"title": "Show", "episode": [{"number": 3}]},
    ),
])
def test_subtitle_suffix_keeps_series_and_release_metadata(stem, options, series):
    plain = parse(f"{stem}.srt", **options)
    tagged = parse(f"{stem}.en.forced.srt", **options)
    assert tagged["series"] == plain["series"] == [series]
    assert tagged["release_group"] == plain["release_group"]
    assert tagged.get("release_version") == plain.get("release_version")
    assert tagged["language"] == ["en"]
    assert tagged["subs_term"] == ["forced"]


def test_subtitle_suffix_keeps_leading_file_index_before_series():
    parsed = parse("03. [Group] Show - 05.en.forced.srt")
    assert parsed["series"] == [{"title": "Show", "episode": [{"number": 5}]}]
    assert parsed["file_index"] == 3
    assert parsed["release_group"] == ["Group"]
    assert parsed["language"] == ["en"]
    assert parsed["subs_term"] == ["forced"]


@pytest.mark.parametrize("name, series, language, subs_term", [
    (
        "Example | Another Name - 01.es-419.cc.ass",
        [{"title": "Example", "episode": [{"number": 1}]}, {"title": "Another Name"}],
        ["es-419"],
        ["cc"],
    ),
    (
        "Show (Alias | Other) - 03.en.forced.srt",
        [{"title": "Show", "episode": [{"number": 3}]}, {"title": "Alias"}, {"title": "Other"}],
        ["en"],
        ["forced"],
    ),
    (
        "Show - 03 [JP|EN].en.forced.srt",
        [{"title": "Show", "episode": [{"number": 3}]}],
        ["JP", "EN"],
        ["forced"],
    ),
])
def test_subtitle_suffix_preserves_pipe_delimited_metadata(name, series, language, subs_term):
    parsed = parse(name)
    assert parsed["file_name"] == name
    assert parsed["series"] == series
    assert parsed["language"] == language
    assert parsed["subs_term"] == subs_term


class FlagLanguageSpan(PossibilityRule):
    pattern = re.compile(r"\.(en-US)\.forced\.srt$")

    @classmethod
    def apply(cls, parser):
        if match := cls.pattern.search(parser.filename):
            for token in parser.get_matched_tokens_range(*match.span(1)):
                token.add_possibility(Tag.EXTRA_INFO, base_score=0.25)


class PreferEpisodesWithForcedSubtitles(ScoreRule):
    descriptorType = Tag.SEQUENCE_NUMBER

    @classmethod
    def apply(cls, token, tokens):
        if any(item.content == "forced" for item in tokens.loop_forward(token)):
            token.add_score(cls.categoryType, 0.25)


def test_custom_rules_see_subtitle_suffix_and_original_positions():
    name = "03.en-US.forced.srt"
    plain = parse(name, debug=True)
    custom = parse(name, rules=[FlagLanguageSpan, PreferEpisodesWithForcedSubtitles], debug=True)

    assert plain["series"] == custom["series"] == [{"episode": [{"number": 3}]}]
    assert "file_index" not in plain
    assert "file_index" not in custom
    assert custom["language"] == ["en-US"]
    assert custom["subs_term"] == ["forced"]

    plain_number, *plain_suffix = plain["_debug"]["tokens"]
    custom_number, *custom_suffix = custom["_debug"]["tokens"]
    assert [t["content"] for t in custom_suffix if "extra_info" in t["possibilities"]] == ["en", "-", "US"]
    assert all("extra_info" not in t["possibilities"] for t in plain_suffix)
    assert (
        custom_number["possibilities"]["sequence_number"]["score"]
        == plain_number["possibilities"]["sequence_number"]["score"] + 0.25
    )
