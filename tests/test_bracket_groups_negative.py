import pytest

from aniparse import parse


@pytest.mark.parametrize("name, groups, series", [
    ("[G][H] Title - 03.mkv", ["G", "H"], {"title": "Title", "episode": [{"number": 3}]}),
    ("[Group] Show (The [Story]) - 01.mkv", ["Group"],
     {"title": "Show (The [Story])", "episode": [{"number": 1}]}),
    ("[Group] Show [Alias] - 01.mkv", ["Group"], {"title": "Show [Alias]", "episode": [{"number": 1}]}),
    ("[G] [An Unusual Series Title] - Another Word.mkv", ["G", "An Unusual Series Title"],
     {"title": "Another Word"}),
])
def test_well_formed_brackets_keep_existing_meaning(name, groups, series):
    metadata = parse(name)
    assert metadata["release_group"] == groups
    assert metadata["series"] == [series]


@pytest.mark.parametrize("name", [
    "[Judas[ Heavy Object - NCED 01.mkv",
    "[[Zero-Raws] Shingeki no Kyojin - 05 (MBS 1280x720 x264 AAC).mp4",
])
def test_malformed_group_stays_intact_without_default_rules(name):
    metadata = parse(name, use_default_rules=False, debug=True)
    assert metadata["file_name"] == name
    assert "".join(token["content"] for token in metadata["_debug"]["tokens"]) == name.rsplit(".", 1)[0]
