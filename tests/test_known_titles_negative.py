import pytest

from aniparse import ParserConfig, parse


@pytest.mark.parametrize("name", [
    "Beyblade.New.X.55.-.Advance.mkv",
    "Beyblade_X_Extra_55_-_Advance.mkv",
    "Beyblade.X.[HEVC].55.-.Advance.mkv",
    "Mob.Psycho.100.Extra.55.-.Arrival.mkv",
    "Other.Show.55.-.Beyblade.X.mkv",
    "Other_Show_55_-_Beyblade_X.mkv",
])
def test_title_hints_do_not_cross_unrelated_tokens(name):
    assert parse(name, titles=["Beyblade X", "Mob Psycho 100"]) == parse(name)


def test_attached_release_group_after_version():
    metadata = parse("Beyblade X 55v4-Group.mkv", titles=["Beyblade X"])
    assert metadata["release_group"] == ["Group"]
    assert metadata["series"] == [{"title": "Beyblade X", "episode": [{"number": 55, "release_version": "4"}]}]


@pytest.mark.parametrize("fuzzy", [False, True])
@pytest.mark.parametrize("name, titles", [
    ("Re:ZERQE03.mkv", ["Re:ZERO"]),
    ("Re:ZERO NextE03.mkv", ["Re:ZERO"]),
    ("Re:ZERO [HEVC] E03.mkv", ["Re:ZERO"]),
    ("SOME01.mkv", ["SOM", "SOME"]),
    ("BEASTARS01.mkv", ["BEASTAR"]),
])
def test_title_hints_do_not_split_unmatched_episode_prefixes(name, titles, fuzzy):
    config = ParserConfig(fuzzy=fuzzy)

    assert parse(name, titles=titles, config=config) == parse(name, config=config)


@pytest.mark.parametrize("fuzzy", [False, True])
def test_exact_full_title_takes_priority_over_an_attached_episode_marker(fuzzy):
    metadata = parse(
        "Re:ZEROE03.mkv",
        titles=["Re:ZERO", "Re:ZEROE03"],
        config=ParserConfig(fuzzy=fuzzy),
    )

    assert metadata["series"] == [{"title": "Re:ZEROE03"}]


@pytest.mark.parametrize("name, title", [
    ("Futsuu no Joshikousei ga [Live] Yatte Mita. - 03.mkv", "Futsuu no Joshikousei ga [Locodol] Yatte Mita."),
    ("Futsuu no Joshikousei ga [Locodol] [Live] Yatte Mita. - 03.mkv",
     "Futsuu no Joshikousei ga [Locodol] Yatte Mita."),
    ("Black Clover Jump Special Anime Festa 2019 - 03.mkv", "Black Clover Jump Special Anime Festa 2018"),
])
def test_catalog_title_keeps_baseline_when_bracketed_words_or_year_differ(name, title):
    assert parse(name, titles=[title]) == parse(name)


def test_catalog_title_does_not_hide_genuine_audio_metadata():
    name = "Evangelion - 03 [AAC 3.0].mkv"
    metadata = parse(name, titles=["Evangelion 3.0 You Can (Not) Redo"])

    assert metadata == parse(name)
    assert metadata["audio_term"] == ["AAC", "3.0"]


@pytest.mark.parametrize("name, title", [
    ("Show 3.0 Other - 03.mkv", "Show 3.0"),
    ("Show 3.0 Other - 03.mkv", "Show 3"),
    ("86 [HEVC] Re:ZEROE03.mkv", "Re:ZERO"),
])
def test_catalog_does_not_match_partial_or_interrupted_title(name, title):
    assert parse(name, titles=[title]) == parse(name)
