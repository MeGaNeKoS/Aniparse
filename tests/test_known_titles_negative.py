import pytest

from aniparse import parse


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
