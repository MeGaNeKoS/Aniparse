import pytest

from aniparse import parse


@pytest.mark.parametrize("name, series", [
    ("5 Centimeters Per Second - 02.mkv",
     {"title": "5 Centimeters Per Second", "episode": [{"number": 2}]}),
    ("86 [1080p] - 03.mkv", {"title": "86", "episode": [{"number": 3}]}),
    ("86 [Eighty Six] - 03.mkv", {"title": "86 [Eighty Six]", "episode": [{"number": 3}]}),
    ("3.5 - 03.mkv", {"title": "3.5", "episode": [{"number": 3}]}),
    ("24.Show - 05.mkv", {"title": "24.Show", "episode": [{"number": 5}]}),
    ("3-gatsu no Lion - 03.mkv", {"title": "3-gatsu no Lion", "episode": [{"number": 3}]}),
    ("01 - Title.mkv", {"episode": [{"number": 1, "title": "Title"}]}),
    ("Show. - 03.mkv", {"title": "Show.", "episode": [{"number": 3}]}),
])
def test_leading_number_belongs_to_series(name, series):
    metadata = parse(name)
    assert "file_index" not in metadata
    assert metadata["series"] == [series]
