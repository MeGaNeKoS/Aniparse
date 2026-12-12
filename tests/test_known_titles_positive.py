import pytest

from aniparse import (
    Aniparse,
    ElementEntry,
    InMemoryWordListProvider,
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
