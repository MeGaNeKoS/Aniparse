import pytest

from aniparse import parse


@pytest.mark.parametrize("name", ["", " \t ", "|", " | | "])
def test_blank_filename_segments_return_none(name):
    assert parse(name) is None
