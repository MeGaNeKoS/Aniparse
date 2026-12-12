import re

import pytest

from aniparse import (
    Aniparse,
    ElementEntry,
    InMemoryWordListProvider,
    ParserConfig,
    PossibilityRule,
    ScoreRule,
    Tag,
    WordListManager,
    parse,
)


class GroupEpisodeRule(PossibilityRule):
    pattern = re.compile(r"\[HnY\] (.+?) (\d+)( - )(.+?)(?: v\d+)?\.mkv", re.IGNORECASE)

    @classmethod
    def apply(cls, parser):
        match = cls.pattern.fullmatch(parser.filename)
        if not match or match[1].endswith(" -"):
            return
        tags = [Tag.SERIES_TITLE, Tag.SEQUENCE_NUMBER, Tag.DELIMITER, Tag.SEQUENCE_TITLE]
        for group, tag in enumerate(tags, 1):
            for token in parser.get_matched_tokens_range(*match.span(group)):
                token.add_possibility(tag, base_score=2.0)


class PreferEpisodes(ScoreRule):
    descriptorType = Tag.SEQUENCE_NUMBER

    @classmethod
    def apply(cls, token, tokens):
        token.add_score(cls.categoryType, 0.25)


class EntireTitle(PossibilityRule):
    @classmethod
    def apply(cls, parser):
        for token in parser.tokens:
            token.add_possibility(Tag.SERIES_TITLE, base_score=1.0)


@pytest.mark.parametrize("fuzzy", [False, True])
def test_titles_keep_builtin_metadata(fuzzy):
    name = "[HnY] Beyblade X 55 - Advance Bey Time Shift v4 [1080p] [HEVC].mkv"
    titles = iter(["Beyblade X", "Mob Psycho 100"])
    parser = Aniparse(titles=titles, config=ParserConfig(fuzzy=fuzzy))
    metadata = parser.parse(name)
    assert metadata["series"] == [{
        "title": "Beyblade X",
        "episode": [{"number": 55, "release_version": "4", "title": "Advance Bey Time Shift"}],
    }]
    assert metadata["release_group"] == ["HnY"]
    assert metadata["video_resolution"] == [{"video_height": 1080, "scan_method": "p"}]
    assert metadata["video_term"] == ["HEVC"]
    assert parser.parse(name) == metadata


def test_title_provider_and_keyword_manager():
    name = "[HnY] Beyblade X 55 - Advance.mkv"
    provider = InMemoryWordListProvider()
    provider.add_word(ElementEntry("Beyblade X", {Tag.SERIES_TITLE}))
    words = WordListManager.with_defaults()
    supplied = parse(name, titles=provider, wordlist_provider=words)
    assert supplied["series"] == [{"title": "Beyblade X", "episode": [{"number": 55, "title": "Advance"}]}]
    assert parse(name, wordlist_provider=words)["series"] == [{"title": "Beyblade X 55 - Advance"}]
    words.add_provider("library", provider)
    assert parse(name, wordlist_provider=words) == supplied


@pytest.mark.parametrize("options", [
    {"rules": [GroupEpisodeRule]},
    {"titles": ["Beyblade X"]},
])
@pytest.mark.parametrize("name, episode", [
    ("[HnY] Beyblade X 55 - Advance Bey Time Shift v4.mkv",
     {"number": 55, "title": "Advance Bey Time Shift", "release_version": "4"}),
    ("[HnY] Beyblade X 55 v4.mkv", {"number": 55, "release_version": "4"}),
    ("[HnY] Beyblade X 55 [1080p].mkv", {"number": 55}),
    ("[HnY] Beyblade X - 55 - Advance Bey Time Shift v4.mkv",
     {"number": 55, "title": "Advance Bey Time Shift", "release_version": "4"}),
    ("[HnY] Beyblade X 55 - Advance.mkv", {"number": 55, "title": "Advance"}),
])
def test_group_episode_formats(name, episode, options):
    metadata = parse(name, **options)
    assert metadata["series"] == [{"title": "Beyblade X", "episode": [episode]}]
    assert metadata["release_group"] == ["HnY"]


def test_custom_rules_are_local_to_parser():
    name = "[HnY] Beyblade X 55 - Advance.mkv"
    rules = iter([GroupEpisodeRule, PreferEpisodes])
    parser = Aniparse(rules=rules)
    metadata = parser.parse(name, debug=True)
    assert metadata["series"] == [{"title": "Beyblade X", "episode": [{"number": 55, "title": "Advance"}]}]
    assert metadata["release_group"] == ["HnY"]
    assert parser.parse(name, debug=True) == metadata
    assert parse(name)["series"] == [{"title": "Beyblade X 55 - Advance"}]
    baseline = parse(name, rules=[GroupEpisodeRule], debug=True)
    assert episode_score(metadata) == episode_score(baseline) + 0.25


def episode_score(metadata):
    number = next(t for t in metadata["_debug"]["tokens"] if t["content"] == "55")
    return number["possibilities"]["sequence_number"]["score"]


def test_replace_rules_in_primary_and_alternative_titles():
    metadata = parse("Show 01 | Alias 02.mkv", rules=[EntireTitle], use_default_rules=False)
    assert metadata["series"] == [{"title": "Show 01"}, {"title": "Alias 02"}]
    assert metadata["file_extension"] == "mkv"
