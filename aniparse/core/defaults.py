"""Default configuration: score rules, possibility rules."""
from __future__ import annotations

from inspect import isabstract
from typing import Iterable, Type, Union

from aniparse.abstraction.parser_base import Possibilities, PossibilityRule
from aniparse.abstraction.score_base import Score, ScoreRule
from aniparse.core.token_tags import Tag

Rule = Union[Type[PossibilityRule], Type[ScoreRule]]


def validate_rule(rule: Rule) -> None:
    if not isinstance(rule, type) or not issubclass(rule, (PossibilityRule, ScoreRule)) or isabstract(rule):
        raise TypeError("Pass concrete PossibilityRule or ScoreRule classes in rules")
    if issubclass(rule, ScoreRule) and rule.descriptorType == Tag.UNKNOWN:
        raise ValueError(f"{rule.__name__} must define descriptorType")


def build_rules(rules: Iterable[Rule], use_default_rules: bool) -> tuple[Possibilities, Score]:
    possibilities = build_default_possibilities() if use_default_rules else Possibilities()
    score = build_default_score() if use_default_rules else Score()
    for rule in rules:
        if issubclass(rule, PossibilityRule):
            possibilities.add_rule(rule)
        else:
            score.add_rule(rule.descriptorType.group, rule)
    return possibilities, score


def build_default_score() -> Score:
    from aniparse.rule.scoring.audio_term_score_rule import AudioTermScoreRule
    from aniparse.rule.scoring.contextual_score_rule import ContextualScoreRule
    from aniparse.rule.scoring.file_checksum_score_rule import FileChecksumScoreRule
    from aniparse.rule.scoring.file_index_score_rule import FileIndexRule
    from aniparse.rule.scoring.positional_score_rule import PositionalScoreRule
    from aniparse.rule.scoring.sequence_number_score_rule import EpisodeNumberScore
    from aniparse.rule.scoring.series_year_score_rule import SeriesYearScore
    from aniparse.rule.scoring.video_resolution_score_rule import (
        VideoResolutionScoreRule,
    )
    from aniparse.rule.scoring.video_term_score_rule import VideoTermScoreRule

    score = Score()
    score.add_rule(Tag.FILE_CHECKSUM, FileChecksumScoreRule)
    score.add_rule(Tag.VIDEO_TERM, VideoTermScoreRule)
    score.add_rule(Tag.AUDIO_TERM, AudioTermScoreRule)
    score.add_rule(Tag.FILE_INDEX, FileIndexRule)
    score.add_rule(Tag.SEQUENCE_NUMBER, EpisodeNumberScore)
    score.add_rule(Tag.VIDEO_RESOLUTION, VideoResolutionScoreRule)
    score.add_rule(Tag.YEAR, SeriesYearScore)
    score.add_rule(Tag.RELEASE_GROUP, PositionalScoreRule)
    score.add_rule(Tag.LANGUAGE, ContextualScoreRule)
    return score


def build_default_possibilities() -> Possibilities:
    from aniparse.rule.possibilities.bracket_content_rule import (
        BracketContentPossibilityRule,
        LeadingBracketPossibilityRule,
    )
    from aniparse.rule.possibilities.checksum_placeholder_rule import (
        ChecksumPlaceholderPossibilityRule,
    )
    from aniparse.rule.possibilities.context_delimiter_rule import (
        ContextDelimiterPossibilityRule,
    )
    from aniparse.rule.possibilities.context_dependent_expansion_rule import (
        ContextDependentExpansionPossibilityRule,
        LocalizedMetadataPossibilityRule,
    )
    from aniparse.rule.possibilities.episode_marker_rule import EpisodeMarkerRule
    from aniparse.rule.possibilities.number_rule import NumberPossibilityRule
    from aniparse.rule.possibilities.release_group_rule import (
        ReleaseGroupPossibilityRule,
    )
    from aniparse.rule.possibilities.title_rule import TitlePossibilityRule
    from aniparse.rule.possibilities.year_rule import YearPossibilityRule
    from aniparse.rule.possibilities.zone_assignment_rule import (
        ZoneAssignmentPossibilityRule,
    )

    possibilities = Possibilities()
    possibilities.add_rule(LeadingBracketPossibilityRule)
    possibilities.add_rule(ChecksumPlaceholderPossibilityRule)
    possibilities.add_rule(ContextDelimiterPossibilityRule)
    possibilities.add_rule(EpisodeMarkerRule)
    possibilities.add_rule(NumberPossibilityRule)
    possibilities.add_rule(YearPossibilityRule)
    possibilities.add_rule(LocalizedMetadataPossibilityRule)
    possibilities.add_rule(BracketContentPossibilityRule)
    possibilities.add_rule(ZoneAssignmentPossibilityRule)
    possibilities.add_rule(ContextDependentExpansionPossibilityRule)
    possibilities.add_rule(ReleaseGroupPossibilityRule)
    possibilities.add_rule(TitlePossibilityRule)
    return possibilities
