from __future__ import annotations

from aniparse.core import constant
from aniparse.core.token import Token

SEPARATOR = constant.COMMA + constant.SPACE


class ReleaseVersions:
    def __init__(self):
        self.values: list[str] = []
        self._current: dict | None = None
        self._outside: dict | None = None
        self._group = None
        self._prefix: list[str] = []

    def select(self, entry: dict, token: Token) -> None:
        self._current = entry
        self._group = token.bracket_group
        if self._group is None:
            self._outside = entry

    def record(self, version: str, token: Token) -> None:
        self.values.append(version)
        entry = self._current
        if token.bracket_group is not self._group and self._outside is not None:
            entry = self._outside
        if entry is None:
            self._prefix.append(version)
            return
        append_version(entry, version)

    def apply_prefix(self, episodes: list[dict]) -> None:
        if not self._prefix or not episodes:
            return
        entry = episodes[0]
        versions = self._prefix
        if "release_version" in entry:
            versions = [*versions, entry["release_version"]]
        entry["release_version"] = SEPARATOR.join(versions)


def append_version(entry: dict, version: str) -> None:
    if "release_version" in entry:
        version = SEPARATOR.join((entry["release_version"], version))
    entry["release_version"] = version
