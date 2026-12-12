import pytest

from aniparse import (
    Aniparse,
    ElementEntry,
    InMemoryWordListProvider,
    ParserConfig,
    Tag,
    WordListManager,
    parse,
)


@pytest.mark.parametrize("name, title, episode", [
    ("Beyblade.X.55.-.Advance.mkv", "Beyblade X", 55),
    ("Beyblade_X_55_-_Advance.mkv", "Beyblade X", 55),
    ("Beyblade.X.55.-.Advance", "Beyblade X", 55),
    ("Beyblade_X_55_-_Advance", "Beyblade X", 55),
    ("Beyblade.X 55 - Advance.mkv", "Beyblade X", 55),
    ("Beyblade X.55 - Advance.mkv", "Beyblade X", 55),
    ("Beyblade X  55 - Advance.mkv", "Beyblade X", 55),
    ("Mob.Psycho.100.01.-.Advance.mkv", "Mob Psycho 100", 1),
    ("Mob.Psycho.100.-.01.-.Advance.mkv", "Mob Psycho 100", 1),
    ("No.6.01.-.Advance.mkv", "No.6", 1),
    ("Dr._Stone_03_-_Advance.mkv", "Dr. Stone", 3),
    ("Dr..Stone.03.-.Advance.mkv", "Dr. Stone", 3),
    ("Evangelion.3.0.01.-.Advance.mkv", "Evangelion 3.0", 1),
    ("009-1 - 03 - Advance.mkv", "009-1", 3),
])
def test_title_separators(name, title, episode):
    metadata = parse(name, titles=[title, "Mob Psycho", "No 6"])
    assert metadata["file_name"] == name
    assert metadata["series"] == [{"title": title, "episode": [{"number": episode, "title": "Advance"}]}]
    assert "file_index" not in metadata
    assert "audio_term" not in metadata
    assert "unknown" not in metadata


@pytest.mark.parametrize("separator", [".", "_", " "])
def test_release_metadata_around_title(separator):
    name = "[HnY] Beyblade X 55 - Advance Bey Time Shift v4 [1080p] [AAC 5.1].mkv".replace(" ", separator)
    words = WordListManager.with_defaults()
    titles = InMemoryWordListProvider()
    titles.add_word(ElementEntry("Beyblade X", {Tag.SERIES_TITLE}))
    words.add_provider("series", titles)
    metadata = Aniparse(wordlist_provider=words).parse(name)
    assert metadata["series"] == [{
        "title": "Beyblade X",
        "episode": [{"number": 55, "release_version": "4", "title": "Advance Bey Time Shift"}],
    }]
    assert metadata["release_group"] == ["HnY"]
    assert metadata["audio_term"] == ["AAC", "5.1"]
    assert metadata["video_resolution"] == [{"video_height": 1080, "scan_method": "p"}]


@pytest.mark.parametrize("separator", [".", "_"])
def test_bare_episode_after_known_title(separator):
    name = f"Beyblade{separator}X{separator}55.mkv"
    metadata = parse(name, titles=["Beyblade X"])
    assert metadata["series"] == [{"title": "Beyblade X", "episode": [{"number": 55}]}]


@pytest.mark.parametrize("separator", [" ", ".", "_"])
@pytest.mark.parametrize("number", ["55v4", "55 v4"])
def test_version_before_episode_title(separator, number):
    name = f"Beyblade X {number} - Advance.mkv".replace(" ", separator)
    metadata = parse(name, titles=["Beyblade X"])
    assert metadata["series"] == [{
        "title": "Beyblade X",
        "episode": [{"number": 55, "release_version": "4", "title": "Advance"}],
    }]
    assert "release_group" not in metadata


@pytest.mark.parametrize("name, title", [
    (".hack SIGN - 03.mkv", ".hack SIGN"),
    (".hack//SIGN - 03.mkv", ".hack//SIGN"),
])
def test_literal_title_start(name, title):
    metadata = parse(filename=name, titles=[title])

    assert metadata["file_name"] == name
    assert metadata["series"] == [{"title": title, "episode": [{"number": 3}]}]


@pytest.mark.parametrize("fuzzy", [False, True])
@pytest.mark.parametrize("name, title", [
    ("No.6E03.mkv", "No.6"),
    ("Dr. StoneE03.mkv", "Dr. Stone"),
    ("Re:ZEROE03.mkv", "Re:ZERO"),
    ("Beyblade XE03.mkv", "Beyblade X"),
    ("Beyblade Xe03.mkv", "Beyblade X"),
])
def test_attached_episode_marker_after_exact_title(name, title, fuzzy):
    metadata = parse(name, titles=[title], config=ParserConfig(fuzzy=fuzzy))

    assert metadata["series"] == [{"title": title, "episode": [{"number": 3}]}]
    assert "unknown" not in metadata


@pytest.mark.parametrize("name, series", [
    ("D.Gray-man_04V2.mkv", {"title": "D.Gray-man", "episode": [{"number": 4, "release_version": "2"}]}),
    ("D.Gray-man S01E03.mkv", {"title": "D.Gray-man", "season": [{"number": 1}], "episode": [{"number": 3}]}),
])
def test_punctuated_title_with_separated_episode(name, series):
    assert parse(name, titles=["D.Gray-man"])["series"] == [series]


@pytest.mark.parametrize("fuzzy", [False, True])
@pytest.mark.parametrize("name, series, release_group", [
    ("[G] Re:ZEROS01E03v2.mkv", {
        "title": "Re:ZERO",
        "season": [{"number": 1}],
        "episode": [{"number": 3, "release_version": "2"}],
    }, ["G"]),
    ("Re:ZEROEP03 - Arrival.mkv", {
        "title": "Re:ZERO",
        "episode": [{"number": 3, "title": "Arrival"}],
    }, None),
])
def test_manager_title_with_attached_season_or_episode_marker(name, series, release_group, fuzzy):
    provider = InMemoryWordListProvider()
    provider.add_word(ElementEntry("Re:ZERO", {Tag.SERIES_TITLE}))
    words = WordListManager.with_defaults()
    words.add_provider("series", provider)
    metadata = Aniparse(wordlist_provider=words, config=ParserConfig(fuzzy=fuzzy)).parse(name)

    assert metadata["series"] == [series]
    assert metadata.get("release_group") == release_group


@pytest.mark.parametrize("name, title, episode", [
    ("[FBI] Baby Princess 3D Paradise Love 01v0 [BD][720p-AAC][457CC066].mkv",
     "Baby Princess 3D Paradise Love", {"number": 1, "release_version": "0"}),
    ("Baby Princess 3D Paradise Love - 03a.mkv",
     "Baby Princess 3D Paradise Love", {"number": 3, "part": "a"}),
    ("3D Kanojo Real Girl - 02b.mkv", "3D Kanojo Real Girl", {"number": 2, "part": "b"}),
])
def test_title_with_digit_and_part_letter(name, title, episode):
    metadata = parse(name, titles=[title])

    assert metadata["series"] == [{"title": title, "episode": [episode]}]


@pytest.mark.parametrize("title", [
    "Evangelion 3.0 You Can (Not) Redo",
    "Futsuu no Joshikousei ga [Locodol] Yatte Mita.",
    "Mezzo(DSA)",
    "Ushio to Tora (TV)",
    "Shingeki no Kyojin (The Final Season)",
    "Black Clover Jump Special Anime Festa 2018",
])
def test_catalog_title_preserves_literal_text_that_resembles_metadata(title):
    metadata = parse(f"{title} - 03.mkv", titles=[title])

    assert metadata["series"] == [{"title": title, "episode": [{"number": 3}]}]
    assert "audio_term" not in metadata
    assert "release_group" not in metadata


@pytest.mark.parametrize("title, marker, episode_details", [
    ("Nanatsu no Taizai S3 Kamigami no Gekirin", " S01E03", {"season": [{"number": 1}]}),
    ("Kotoura-san Special Short Anime 'Haruka's Room'", "E03", {}),
    ("Magical☆Star Kanon 100% OVA", "S01E03", {"season": [{"number": 1}]}),
])
def test_catalog_title_preserves_internal_text_before_episode_marker(title, marker, episode_details):
    metadata = parse(f"{title}{marker}.mkv", titles=[title])

    assert metadata["series"] == [{"title": title, "episode": [{"number": 3}], **episode_details}]
    assert "release_group" not in metadata


@pytest.mark.parametrize("name, file_index, series_details", [
    ("01. [G] Re:ZEROS01E03.mkv", 1, {"season": [{"number": 1}]}),
    ("03 [G] Re:ZEROE03.mkv", 3, {}),
])
def test_attached_markers_after_file_index_and_release_group(name, file_index, series_details):
    metadata = parse(name, titles=["Re:ZERO"])

    assert metadata["file_index"] == file_index
    assert metadata["release_group"] == ["G"]
    assert metadata["series"] == [{"title": "Re:ZERO", "episode": [{"number": 3}], **series_details}]


@pytest.mark.parametrize("name, title, resolution", [
    ("Mezzo(DSA).mkv", "Mezzo(DSA)", None),
    ("Evangelion 3.0 You Can (Not) Redo [1080p].mkv", "Evangelion 3.0 You Can (Not) Redo",
     [{"video_height": 1080, "scan_method": "p"}]),
])
def test_literal_catalog_title_without_episode(name, title, resolution):
    metadata = parse(name, titles=[title])

    assert metadata["series"] == [{"title": title}]
    assert metadata.get("video_resolution") == resolution
    assert "audio_term" not in metadata
    assert "release_group" not in metadata
