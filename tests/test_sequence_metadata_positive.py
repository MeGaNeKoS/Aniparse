import json

import pytest

from aniparse import Metadata, parse


@pytest.mark.parametrize("name, sequences", [
    ("Show - 01-03 (11-13) - Arrival.mkv", {
        "episode": [{
            "start": {"number": 1},
            "end": {"number": 3},
            "alternative": [{"start": {"number": 11}, "end": {"number": 13}}],
            "title": "Arrival",
        }],
    }),
    ("Show - 01-03 (11 & 13).mkv", {
        "episode": [{"start": {"number": 1}, "end": {"number": 3}, "alternative": [{"number": 11}, {"number": 13}]}],
    }),
    ("Show - 01-03 (11).mkv", {
        "episode": [{"start": {"number": 1}, "end": {"number": 3}, "alternative": [{"number": 11}]}],
    }),
    ("Show - 01.5-02.5 (11.5-12.5).mkv", {
        "episode": [{
            "start": {"number": 1.5},
            "end": {"number": 2.5},
            "alternative": [{"start": {"number": 11.5}, "end": {"number": 12.5}}],
        }],
    }),
    ("Show - 01v2-03v3 (11v4-13v5).mkv", {
        "episode": [{
            "start": {"number": 1, "release_version": "2"},
            "end": {"number": 3, "release_version": "3"},
            "alternative": [{
                "start": {"number": 11, "release_version": "4"},
                "end": {"number": 13, "release_version": "5"},
            }],
        }],
    }),
    ("Show - 01 (11.5).mkv", {
        "episode": [{"number": 1, "alternative": [{"number": 11.5}]}],
    }),
    ("Show [E03] - Arrival.mkv", {
        "episode": [{"number": 3, "title": "Arrival"}],
    }),
    ("Show Vol.1-3 - Arrival.mkv", {
        "volume": [{"start": {"number": 1}, "end": {"number": 3}, "title": "Arrival"}],
    }),
])
def test_sequence_metadata_survives_serialization(name, sequences):
    metadata = parse(name, debug=True)
    assert metadata["series"] == [{"title": "Show", **sequences}]
    assert "release_group" not in metadata

    saved_metadata = json.loads(json.dumps(metadata))
    reloaded = Metadata.from_dict(saved_metadata).to_dict()
    assert reloaded == {key: value for key, value in metadata.items() if key not in {"_confidence", "_debug"}}
