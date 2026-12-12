import pytest

from aniparse import Aniparse, ParserConfig, PossibilityRule, ScoreRule, parse


class MissingDescriptor(ScoreRule):
    @classmethod
    def apply(cls, token, tokens):
        raise AssertionError


@pytest.mark.parametrize("options, error", [
    ({"titles": "Beyblade X"}, TypeError),
    ({"titles": [123]}, TypeError),
    ({"titles": ["  "]}, ValueError),
    ({"rules": [object]}, TypeError),
    ({"rules": [PossibilityRule]}, TypeError),
    ({"rules": [MissingDescriptor]}, ValueError),
])
def test_invalid_options(options, error):
    with pytest.raises(error):
        Aniparse(**options)


def test_near_title_does_not_match_even_with_fuzzy_keywords():
    name = "Beyblade X 55 - Advance.mkv"
    config = ParserConfig(fuzzy=True)
    assert parse(name, config=config, titles=["Beyblade Y"]) == parse(name, config=config)
