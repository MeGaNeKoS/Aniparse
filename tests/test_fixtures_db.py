"""DB-dependent test fixtures — require custom_keywords (simulated DB lookups)."""
import pytest
from aniparse import Aniparse, ParserConfig
from aniparse.abstraction.parser_base import Possibilities
from aniparse.core.parser import Parser
from aniparse.api import _build_default_wordlist
from aniparse.core.token_tags import Tag
from aniparse.keyword import ElementEntry
from aniparse.wordlist import InMemoryWordListProvider
from tests.fixtures.episode_titles import episode_titles_db
from tests.fixtures.basic_episodes import basic_episodes_db
from tests.conftest import run_fixture


@pytest.mark.parametrize("fixture", basic_episodes_db, ids=lambda f: f.file_name[:60])
def test_basic_episodes_db(fixture):
    run_fixture(fixture)


@pytest.mark.parametrize("fixture", episode_titles_db, ids=lambda f: f.file_name[:60])
def test_episode_titles_db(fixture):
    run_fixture(fixture)


@pytest.mark.parametrize("fuzzy", [False, True])
def test_known_title_keeps_number_candidate(fuzzy):
    words = _build_default_wordlist()
    titles = InMemoryWordListProvider()
    titles.add_word(ElementEntry(word="Example 99", categories={Tag.SERIES_TITLE}))
    words.add_provider("anime", titles)
    parser = Aniparse(wordlist_provider=words, config=ParserConfig(fuzzy=fuzzy))
    result = parser.parse("Example 99 07 - Arrival.mkv", debug=True)
    number = next(token for token in result["_debug"]["tokens"] if token["content"] == "99")
    assert "sequence_number" in number["possibilities"]
    assert number["possibilities"]["title"]["descriptor"] == "series_title"

    episode = next(token for token in result["_debug"]["tokens"] if token["content"] == "07")
    assert episode["category"] == "sequence_number"
    assert episode["possibilities"]["title"]["descriptor"] == "series_title"


def test_plain_title_without_default_rules():
    words = _build_default_wordlist()
    titles = InMemoryWordListProvider()
    titles.add_word(ElementEntry(word="Monster", categories={Tag.SERIES_TITLE}))
    words.add_provider("anime", titles)
    result = Parser("Monster.mkv", words, Possibilities()).parse()
    assert result["series"] == [{"title": "Monster"}]
