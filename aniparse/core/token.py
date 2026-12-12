from __future__ import annotations

import weakref
from collections.abc import Collection
from typing import Union, Iterator, Literal, List, Dict, Optional

from aniparse.abstraction.keyword_base import ElementEntry
from aniparse.core.token_tags import Tag

PossibilityAction = Literal['add', 'remove']


class Possibility:
    __slots__ = ('descriptor', 'score', 'element')

    def __init__(self, descriptor: Tag, score: float = 0.0, element: Optional[ElementEntry] = None):
        self.descriptor = descriptor
        self.score = score
        self.element = element

    def __repr__(self):
        return f"Possibility({self.descriptor.value}, score={self.score})"


class Token:
    """
    A class representing a token in a filename.
    """

    def __init__(self, content: str, index: int, category: Tag = Tag.UNKNOWN):
        self.content = content
        self.original = content
        self.index = index
        self._category = category
        self._possibilities: Dict[Tag, Possibility] = {}
        self._observers = weakref.WeakSet()
        self.zone: Optional[str] = None
        self.bracket_group = None  # Set by rhythm analysis (BracketGroup or None)
        self.split_boundary: bool = False  # Set by resplit — marks group break for compose

    def __repr__(self) -> str:
        return (f"Token(\n"
                f"\tcontent=\"{self.content}\"\n"
                f"\tcategory=\"{self.category}\"\n"
                f"\tpossibilities={[pos for pos in self.possibilities]}\n)")

    @property
    def possibilities(self) -> Dict[Tag, Possibility]:
        return self._possibilities

    @possibilities.setter
    def possibilities(self, new_possibilities):
        raise AttributeError('Cannot set possibilities directly. Use add_possibility and remove_possibility instead.')

    @property
    def category(self):
        return self._category

    @category.setter
    def category(self, new_category):
        raise AttributeError('Cannot set category directly.')

    def _resolve_category(self, category: Tag) -> None:
        previous = self._category
        if category != previous:
            self._category = category
            self._notify_category_observers(previous)

    def add_possibility(self, possibilities: Tag | Collection[Tag],
                        element: Optional[ElementEntry] = None, base_score: float = 0.0):
        """Adds one or more possibilities to the token."""
        if isinstance(possibilities, Tag):
            possibilities = [possibilities]

        for possibility in possibilities:
            label = possibility.group
            if label not in self._possibilities:
                self._possibilities[label] = Possibility(
                    descriptor=possibility,
                    score=base_score,
                    element=element,
                )
            elif base_score > self._possibilities[label].score:
                # Update score if higher (e.g., regex match overrides keyword match)
                self._possibilities[label] = Possibility(
                    descriptor=possibility,
                    score=base_score,
                    element=element or self._possibilities[label].element,
                )

        self._notify_possibilities_observers('add', possibilities)

    def remove_possibility(self, possibilities: Tag | Collection[Tag] | None = None):
        """Removes one or more possibilities from the token."""
        if possibilities is None:
            possibilities = list(self._possibilities)
        elif isinstance(possibilities, Tag):
            possibilities = [possibilities]

        removed = []
        for possibility in possibilities:
            label = self._possibility_label(possibility)
            if label is not None:
                del self._possibilities[label]
                removed.append(possibility)

        if removed:
            self._notify_possibilities_observers('remove', removed)

    def _possibility_label(self, tag: Tag) -> Tag | None:
        if tag in self._possibilities:
            return tag
        label = tag.group
        if label == tag:
            return None
        possibility = self._possibilities.get(label)
        if possibility is not None and possibility.descriptor == tag:
            return label
        return next((key for key, candidate in self._possibilities.items() if candidate.descriptor == tag), None)

    def add_score(self, label: Tag, delta: float):
        """Add delta to score for a given label."""
        possibility = self._possibility_label(label)
        if possibility is not None:
            self._possibilities[possibility].score += delta

    def get_score(self, label: Tag) -> float:
        """Get the score for a given label, 0.0 if not present."""
        possibility = self._possibility_label(label)
        return self._possibilities[possibility].score if possibility is not None else 0.0

    def get_best_possibility(self) -> Optional[tuple[Tag, Possibility]]:
        """Return (Label, Possibility) with highest score, or None."""
        if not self._possibilities:
            return None
        return max(self._possibilities.items(), key=lambda x: x[1].score)

    def _notify_category_observers(self, old_category: Tag):
        for observer in self._observers:
            callback = getattr(observer, 'token_category_changed', None)
            if callback is not None:
                callback(self, old_category)

    def _notify_possibilities_observers(self, action: PossibilityAction, possibilities: Collection[Tag]):
        for observer in self._observers:
            callback = getattr(observer, 'token_possibilities_changed', None)
            if callback is not None and getattr(callback, '__func__', None) is not Tokens.token_possibilities_changed:
                callback(self, action, possibilities)

    def add_observer(self, observer: 'Tokens'):
        self._observers.add(observer)

    def remove_observer(self, observer: 'Tokens'):
        self._observers.discard(observer)


class Tokens:
    """
    A container for a list of tokens, each associated with one or more categories.
    """

    def __init__(self):
        self.tokens: List[Token] = []
        self._lookup_category: dict[Tag, list[Token]] | None = None
        self._contexts: dict[Token, Tokens] = {}
        self._suffix: tuple[Token, ...] = ()

    def __iter__(self) -> Iterator[Token]:
        return iter(self.tokens)

    @property
    def lookup_category(self) -> dict[Tag, list[Token]]:
        if self._lookup_category is None:
            categories: dict[Tag, list[Token]] = {}
            for token in dict.fromkeys(self.tokens):
                categories.setdefault(token.category, []).append(token)
            self._lookup_category = categories
        return self._lookup_category

    @property
    def lookup_possibilities(self) -> dict[Tag, list[Token]]:
        possibilities: dict[Tag, list[Token]] = {}
        for token in dict.fromkeys(self.tokens):
            labels = set(token.possibilities)
            labels.update(candidate.descriptor for candidate in token.possibilities.values())
            for label in labels:
                possibilities.setdefault(label, []).append(token)
        return possibilities

    def add_token(self, token: Token):
        self.tokens.append(token)
        self._lookup_category = None
        token.add_observer(self)

    def separate_suffix(self, start: int) -> None:
        self._suffix = tuple(self.tokens[start:])
        del self.tokens[start:]
        self._lookup_category = None

    def restore_suffix(self) -> None:
        if not self._suffix:
            return
        for section in (self.tokens, self._suffix):
            context = Tokens()
            for token in section:
                context.add_token(token)
                self._contexts[token] = context
        self.tokens.extend(self._suffix)
        self._lookup_category = None
        self._suffix = ()

    def context_for(self, token: Token) -> Tokens:
        return self._contexts.get(token, self)

    @staticmethod
    def find_in_tokens(
            tokens: list[Token],
            category_in: list[Tag] = None,
            category_not_in: list[Tag] = None,
            content_in: list[str] = None,
            content_not_in: list[str] = None) -> Union['Token', None]:
        for token in tokens:
            if (category_in and token.category not in category_in
                    or category_not_in and token.category in category_not_in
                    or content_in and token.content not in content_in
                    or content_not_in and token.content in content_not_in):
                continue
            return token
        return None

    def find_next(self,
                  token: Token = None,
                  category_in: list[Tag] = None,
                  category_not_in: list[Tag] = None,
                  content_in: list[str] = None,
                  content_not_in: list[str] = None) -> Union['Token', None]:
        if token is not None:
            tokens = self.tokens[self.get_index(token) + 1:]
        else:
            tokens = self.tokens
        return self.find_in_tokens(tokens, category_in, category_not_in, content_in, content_not_in)

    def find_prev(self,
                  token: Token = None,
                  category_in: list[Tag] = None,
                  category_not_in: list[Tag] = None,
                  content_in: list[str] = None,
                  content_not_in: list[str] = None) -> Union['Token', None]:
        if token is None:
            tokens = self.tokens[::-1]
        else:
            tokens = self.tokens[:self.get_index(token)][::-1]
        return self.find_in_tokens(tokens, category_in, category_not_in, content_in, content_not_in)

    def find_in_between(self,
                        start_token: Token = None,
                        end_token: Token = None,
                        category_in: list[Tag] = None,
                        category_not_in: list[Tag] = None,
                        content_in: list[str] = None,
                        content_not_in: list[str] = None) -> Union['Token', None]:
        start_index = self.get_index(start_token) + 1 if start_token is not None else 0
        end_index = self.get_index(end_token) if end_token is not None else len(self.tokens)
        if start_index >= end_index:
            return None
        tokens = self.tokens[start_index:end_index]
        return self.find_in_tokens(tokens, category_in, category_not_in, content_in, content_not_in)

    def get_categories(self, category: Tag):
        return self.lookup_category.get(category, [])

    def get_token(self, index: int) -> Union[Token, None]:
        """Retrieve the token by a given character position in the filename."""
        for token in self.tokens:
            if token.index == index:
                return token
        return None

    def get_index(self, token: Token) -> int:
        return self.tokens.index(token)

    def insert(self, index: int, token: Token) -> None:
        self.tokens.insert(index, token)
        self._lookup_category = None
        token.add_observer(self)

    def insert_after(self, token: Token, new_token: Token) -> None:
        self.insert(self.get_index(token) + 1, new_token)

    def insert_before(self, token: Token, new_token: Token) -> None:
        self.insert(self.get_index(token), new_token)

    def loop_forward(self,
                     begin: Token = None,
                     end: Token = None,
                     category: Union[Tag, list[Tag]] = None) -> Iterator[Token]:
        begin_index = self.get_index(begin) + 1 if begin else 0
        end_index = self.get_index(end) if end else len(self.tokens)
        tokens = self.tokens[begin_index:end_index]
        for token in tokens:
            if category:
                if token.category not in category:
                    continue
            yield token

    def loop_backward(self,
                      end: Token = None,
                      begin: Token = None,
                      category: Union[Tag, list[Tag]] = None) -> Iterator[Token]:
        end_index = self.get_index(end) if end else len(self.tokens)
        begin_index = self.get_index(begin) + 1 if begin else 0
        tokens = self.tokens[begin_index:end_index][::-1]
        for token in tokens:
            if category:
                if isinstance(category, list):
                    if token.category not in category:
                        continue
                elif token.category != category:
                    continue
            yield token

    def remove_token(self, token: Token):
        self.tokens.remove(token)
        self._lookup_category = None
        if token not in self.tokens:
            token.remove_observer(self)
            context = self._contexts.pop(token, None)
            if context is not None:
                context.remove_token(token)

    def token_category_changed(self, token: Token, old_category: Tag):
        self._lookup_category = None

    def token_possibilities_changed(self, token: Token, action: PossibilityAction,
                                    possibilities: Collection[Tag]) -> None:
        return None
