import json

import pytest

from aniparse import Metadata, parse


@pytest.mark.parametrize("name, extension", [
    ("| Show", None),
    ("| Show.mkv", "mkv"),
    ("Show | .mkv", "mkv"),
])
def test_empty_filename_segments_do_not_create_titles(name, extension):
    metadata = parse(name)

    assert metadata["file_name"] == name
    assert metadata.get("file_extension") == extension
    assert metadata["series"] == [{"title": "Show"}]


def test_subtitle_alternative_with_empty_segments():
    name = "| Show - 03 | | Alias.en.forced.srt"
    metadata = parse(name)

    assert metadata["file_name"] == name
    assert metadata["file_extension"] == "srt"
    assert metadata["series"] == [{"title": "Show", "episode": [{"number": 3}]}, {"title": "Alias"}]
    assert metadata["language"] == ["en"]
    assert metadata["subs_term"] == ["forced"]


def test_folder_context_survives_metadata_json_round_trip():
    metadata = parse(path="Some Show/Season 2/Episode 03.mkv", debug=True)
    restored = Metadata.from_dict(json.loads(json.dumps(metadata))).to_dict()

    assert restored == {
        "file_name": "Episode 03.mkv",
        "file_extension": "mkv",
        "folder_name": "Some Show/Season 2",
        "series": [{"title": "Some Show", "season": [{"number": 2}], "episode": [{"number": 3}]}],
    }
