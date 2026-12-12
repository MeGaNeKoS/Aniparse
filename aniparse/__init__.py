"""Aniparse — Anime filename parser."""
from aniparse.abstraction.keyword_base import ElementEntry, WordListProvider
from aniparse.abstraction.parser_base import PossibilityRule
from aniparse.abstraction.score_base import ScoreRule
from aniparse.api import Aniparse, parse
from aniparse.config import ParserConfig
from aniparse.core.token_tags import Tag
from aniparse.output_schemas import Metadata
from aniparse.wordlist import InMemoryWordListProvider, WordListManager

__all__ = [
    "Aniparse",
    "ElementEntry",
    "InMemoryWordListProvider",
    "Metadata",
    "ParserConfig",
    "PossibilityRule",
    "ScoreRule",
    "Tag",
    "WordListManager",
    "WordListProvider",
    "parse",
]
