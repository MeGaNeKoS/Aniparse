from __future__ import annotations

from aniparse.config import ParserConfig
from aniparse.core.numbers import episode_fraction, matches_range_symbol
from aniparse.core.token import Token
from aniparse.core.token_tags import Tag
from aniparse.core.versions import append_version


class SequenceGroups:
    def __init__(self, tokens: list[Token], config: ParserConfig):
        self._tokens = tokens
        self._config = config
        self._positions: dict[Token, int] = {}
        self._alternative_tokens: list[Token] = []

    def add_alternative(self, episode: dict, entry: dict, index: int) -> dict:
        alternatives = episode.setdefault("alternative", [])
        if alternatives:
            fraction = episode_fraction(self._alternative_tokens[-1], self._tokens, index)
            if fraction is not None:
                alternatives[-1]["number"] = fraction
                return alternatives[-1]
        alternatives.append(entry)
        self._alternative_tokens.append(self._tokens[index])
        return entry

    def group_alternatives(self, episodes: list[dict]) -> None:
        offset = 0
        for episode in episodes:
            alternatives = episode.get("alternative")
            if not alternatives:
                continue
            stop = offset + len(alternatives)
            episode["alternative"] = self.group(alternatives, self._alternative_tokens[offset:stop])
            offset = stop

    def group(self, entries: list[dict], tokens: list[Token]) -> list[dict]:
        if len(entries) < 2:
            return entries
        grouped = []
        index = 0
        while index < len(entries):
            entry = entries[index]
            if index + 1 < min(len(entries), len(tokens)):
                separator = self._separator(tokens[index], tokens[index + 1])
                pair = self._combine(entry, entries[index + 1], separator)
                if pair is not None:
                    grouped.append(pair)
                    index += 2
                    continue
            grouped.append(entry)
            index += 1
        return grouped

    def _separator(self, first: Token, second: Token) -> str | None:
        if first.bracket_group is not second.bracket_group:
            return None
        if not self._positions:
            self._positions = {token: i for i, token in enumerate(self._tokens)}
        for index in range(self._positions[first] + 1, self._positions[second]):
            token = self._tokens[index]
            if token.category == Tag.SEQUENCE_RANGE and token.bracket_group is first.bracket_group:
                return token.content
        return None

    def _combine(self, start: dict, end: dict, separator: str | None) -> dict | None:
        if not separator or matches_range_symbol(separator, self._config.range_connectors):
            return None
        left, right = start.get("number"), end.get("number")
        if not isinstance(left, (int, float)) or not isinstance(right, (int, float)) or left > right:
            return None
        if matches_range_symbol(separator, self._config.range_total):
            start["total"] = right
            if version := end.get("release_version"):
                append_version(start, version)
            return start
        pair = {"start": start, "end": end}
        alternatives = start.pop("alternative", []) + end.pop("alternative", [])
        if alternatives:
            pair["alternative"] = alternatives
        return pair
