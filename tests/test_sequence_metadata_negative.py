import json

import pytest

from aniparse import Metadata, parse


@pytest.mark.parametrize("name, episode, file_metadata", [
    ("Show - 01 (11) -GROUP.mkv", {"number": 1, "alternative": [{"number": 11}]}, {"release_group": ["GROUP"]}),
    ("[G] Show - 01 (11.5).mkv", {"number": 1, "alternative": [{"number": 11.5}]}, {"release_group": ["G"]}),
    ("Show - 01 [AAC 5.1].mkv", {"number": 1}, {"audio_term": ["AAC", "5.1"]}),
])
def test_release_and_audio_metadata_stay_at_file_level(name, episode, file_metadata):
    metadata = parse(name)
    expected = {
        "file_name": name,
        "file_extension": "mkv",
        "series": [{"title": "Show", "episode": [episode]}],
        **file_metadata,
    }
    assert {key: value for key, value in metadata.items() if key != "_confidence"} == expected
    assert Metadata.from_dict(json.loads(json.dumps(metadata))).to_dict() == expected


def test_missing_optional_fields_in_content_type_range_are_omitted():
    metadata = {
        "file_name": "Show.mkv",
        "series": [{
            "title": "Show",
            "content_type": [{
                "start": {"number": 1, "identifier": "NCOP", "release_version": None},
                "end": {"number": 3},
                "alternative": None,
                "title": None,
            }],
        }],
    }
    assert Metadata.from_dict(metadata).to_dict() == {
        "file_name": "Show.mkv",
        "series": [{
            "title": "Show",
            "content_type": [{"start": {"number": 1, "identifier": "NCOP"}, "end": {"number": 3}}],
        }],
    }
