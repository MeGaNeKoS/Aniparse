import pytest

from aniparse import PossibilityRule, ScoreRule, Tag, parse


def test_sibling_descriptor_and_empty_removal_leave_title_score_unchanged():
    title_score = 1.0

    class KeepSeriesTitle(PossibilityRule):
        @classmethod
        def apply(cls, parser):
            token = next(iter(parser.tokens))
            token.add_possibility(Tag.SERIES_TITLE, base_score=title_score)
            token.add_score(Tag.SEQUENCE_TITLE, 2.0)
            token.remove_possibility(Tag.SEQUENCE_TITLE)
            token.remove_possibility([])
            assert token.get_score(Tag.SEQUENCE_TITLE) == 0.0
            assert token.get_score(Tag.SERIES_TITLE) == title_score

    metadata = parse("Zebra.mkv", rules=[KeepSeriesTitle], use_default_rules=False, debug=True)
    assert metadata["series"] == [{"title": "Zebra"}]
    assert metadata["_debug"]["tokens"][0]["possibilities"]["title"]["score"] == title_score


def test_removing_a_candidate_skips_later_scorers_for_that_candidate():
    removed = []

    class RemoveEpisodePrefix(ScoreRule):
        descriptorType = Tag.EPISODE

        @classmethod
        def apply(cls, token, tokens):
            removed.append(token.content)
            token.remove_possibility(cls.descriptorType)

    class LaterEpisodeScorer(ScoreRule):
        descriptorType = Tag.EPISODE

        @classmethod
        def apply(cls, token, tokens):
            pytest.fail(f"Episode scorer ran after removing {token.content}")

    parse("Show S02E03.mkv", rules=[RemoveEpisodePrefix, LaterEpisodeScorer])
    assert removed == ["E"]
