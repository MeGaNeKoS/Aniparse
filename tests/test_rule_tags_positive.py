import pytest

from aniparse import PossibilityRule, ScoreRule, Tag, parse


def test_replacing_a_title_descriptor_updates_lookups_and_output():
    class ReplaceTitle(PossibilityRule):
        @classmethod
        def apply(cls, parser):
            tokens = parser.tokens
            token = next(iter(tokens))
            token.add_possibility(Tag.SERIES_TITLE, base_score=1.0)
            token.add_possibility(Tag.SERIES_TITLE, base_score=2.0)
            for tag in (Tag.SERIES_TITLE, Tag.TITLE):
                assert tokens.lookup_possibilities[tag] == [token]
                assert token.get_score(tag) == 2.0

            token.remove_possibility(Tag.SERIES_TITLE)
            assert Tag.SERIES_TITLE not in tokens.lookup_possibilities
            assert Tag.TITLE not in tokens.lookup_possibilities
            token.add_possibility(Tag.RELEASE_GROUP, base_score=1.0)

    metadata = parse("Zebra.mkv", rules=[ReplaceTitle], use_default_rules=False)
    assert metadata["release_group"] == ["Zebra"]
    assert "series" not in metadata


@pytest.mark.parametrize("target, expected_tokens", [
    (Tag.SEASON, ["S"]),
    (Tag.EPISODE, ["E"]),
    (Tag.SEQUENCE_PREFIX, ["S", "E"]),
])
def test_scorer_targets_requested_prefixes(target, expected_tokens):
    bonus = 0.25
    adjusted = []

    class AdjustPrefix(ScoreRule):
        descriptorType = target

        @classmethod
        def apply(cls, token, tokens):
            adjusted.append(token.content)
            token.add_score(cls.descriptorType, bonus)

    name = "Show S02E03 - Arrival.mkv"
    baseline = parse(name, debug=True)
    scored = parse(name, rules=[AdjustPrefix], debug=True)
    assert adjusted == expected_tokens

    for before, after in zip(baseline["_debug"]["tokens"], scored["_debug"]["tokens"], strict=True):
        if before["content"] in expected_tokens:
            prefix = Tag.SEQUENCE_PREFIX.value
            assert after["possibilities"][prefix]["score"] == before["possibilities"][prefix]["score"] + bonus
        else:
            assert after["possibilities"] == before["possibilities"]


@pytest.mark.parametrize("order", [
    (Tag.SEASON, Tag.SEQUENCE_NUMBER),
    (Tag.SEQUENCE_NUMBER, Tag.SEASON),
])
def test_season_and_number_scorers_follow_registration_order(order):
    applied = []

    class RecordSeason(ScoreRule):
        descriptorType = Tag.SEASON

        @classmethod
        def apply(cls, token, tokens):
            applied.append((token.content, cls.descriptorType))

    class RecordNumber(ScoreRule):
        descriptorType = Tag.SEQUENCE_NUMBER

        @classmethod
        def apply(cls, token, tokens):
            applied.append((token.content, cls.descriptorType))

    rules = {Tag.SEASON: RecordSeason, Tag.SEQUENCE_NUMBER: RecordNumber}
    parse("Show 02x03.mkv", rules=[rules[tag] for tag in order])
    assert applied == [("02", tag) for tag in order] + [("03", Tag.SEQUENCE_NUMBER)]


def test_token_lookups_include_split_title_and_subtitle_suffix():
    observed = []

    class RecordTokens(PossibilityRule):
        @classmethod
        def apply(cls, parser):
            tokens = parser.tokens
            observed.append(tokens)
            expected = {
                Tag.SERIES_TITLE: ["Re", ":", "ZERO"],
                Tag.EPISODE: ["E"],
                Tag.LANGUAGE: ["en"],
                Tag.SUBS_TERM: ["forced"],
            }
            for tag, contents in expected.items():
                assert [token.content for token in tokens.lookup_possibilities[tag]] == contents

    metadata = parse("Re:ZEROE03.en.forced.srt", titles=["Re:ZERO"], rules=[RecordTokens])
    assert metadata["series"] == [{"title": "Re:ZERO", "episode": [{"number": 3}]}]
    tokens, = observed
    expected = {
        Tag.TITLE: ["Re", ":", "ZERO"],
        Tag.SEQUENCE_PREFIX: ["E"],
        Tag.LANGUAGE: ["en"],
        Tag.SUBS_TERM: ["forced"],
    }
    for tag, contents in expected.items():
        assert [token.content for token in tokens.get_categories(tag)] == contents
