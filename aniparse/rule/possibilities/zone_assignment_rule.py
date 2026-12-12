from aniparse.core import constant
from aniparse.core.constant import (
    ZONE_TITLE, ZONE_TRANSITION, ZONE_METADATA, BASE_METADATA_LABELS,
)
from aniparse.abstraction.parser_base import PossibilityRule, AbstractParser
from aniparse.core.numbers import precedes_episode_title
from aniparse.core.token import Token
from aniparse.core.token_tags import Tag

TITLE_SPACING = (constant.SPACE, constant.DOT, constant.UNDERSCORE)
EPISODE_LABELS = {Tag.SEQUENCE_NUMBER, Tag.SEQUENCE_PART, Tag.RELEASE_VERSION}
ORDINARY_WORD_LABELS = {Tag.CONTEXT_DEPENDENT}
TITLE_WORD_LABELS = ORDINARY_WORD_LABELS | {Tag.LANGUAGE, Tag.RELEASE_INFORMATION}
MIN_LANGUAGE_NAME_LENGTH = 4
ENDING_WORDS = {"end", "final"}

METADATA_LABELS = BASE_METADATA_LABELS | {
    Tag.RELEASE_INFORMATION, Tag.RELEASE_VERSION_PREFIX, Tag.EXTRA_INFO,
}


class ZoneAssignmentPossibilityRule(PossibilityRule):
    @classmethod
    def apply(cls, parser: AbstractParser):
        tokens = parser.tokens.tokens

        # Pass 1: assign zones
        zone = ZONE_TITLE
        depth = 0
        seen_non_bracket = False  # have we seen any non-bracket content yet?
        zone_stack = []  # save zone before entering brackets

        for i, token in enumerate(tokens):
            c = token.content

            if c in constant.OPEN_BRACKETS:
                token.zone = ZONE_TRANSITION
                zone_stack.append(zone)
                depth += 1
                continue
            if c in constant.CLOSE_BRACKETS:
                token.zone = ZONE_TRANSITION
                depth -= 1
                if depth <= 0:
                    depth = 0
                    # Restore pre-bracket zone
                    zone = zone_stack.pop() if zone_stack else ZONE_TITLE
                    # If we haven't seen non-bracket content yet, stay in title zone
                    if not seen_non_bracket:
                        zone = ZONE_TITLE
                continue

            if depth > 0:
                token.zone = ZONE_METADATA
                continue

            # Track that we've seen non-bracket content
            if not (len(c) == 1 and c in constant.DELIMITERS):
                seen_non_bracket = True

            # Context delimiter — check if followed by metadata
            if Tag.CONTEXT_DELIMITER in token.possibilities:
                if cls._followed_by_metadata(tokens, i):
                    token.zone = ZONE_TRANSITION
                    zone = ZONE_METADATA
                elif zone == ZONE_TITLE and cls._followed_by_comma_list(tokens, i):
                    token.zone = ZONE_TRANSITION
                    zone = ZONE_METADATA
                else:
                    token.zone = zone  # title-internal dash
                continue

            # SEQUENCE_PREFIX + number → structural boundary
            if Tag.SEQUENCE_PREFIX in token.possibilities and cls._has_following_number(tokens, i):
                token.zone = ZONE_METADATA
                zone = ZONE_METADATA
                continue

            token.zone = zone

        # Pass 2: clean up possibilities based on zones
        for i, token in enumerate(tokens):
            # TYPE/SEQUENCE_PREFIX followed by number → boost to beat LANGUAGE
            if (Tag.LANGUAGE in token.possibilities
                    and (Tag.SEQUENCE_PREFIX in token.possibilities
                         or Tag.TYPE in token.possibilities)
                    and cls._has_following_number(tokens, i)):
                if Tag.SEQUENCE_PREFIX in token.possibilities:
                    token.add_score(Tag.SEQUENCE_PREFIX, 1.0)
                if Tag.TYPE in token.possibilities:
                    token.add_score(Tag.TYPE, 1.0)
            # SEQUENCE_PREFIX without following number → remove prefix
            # But only for season/episode/volume prefixes, not content types (e.g. "clean ending")
            if (token.zone in (ZONE_TITLE, ZONE_METADATA)
                    and Tag.SEQUENCE_PREFIX in token.possibilities
                    and not cls._has_following_number(tokens, i)):
                poss = token.possibilities[Tag.SEQUENCE_PREFIX]
                if poss.descriptor in (Tag.SEASON, Tag.EPISODE, Tag.VOLUME):
                    token.remove_possibility(Tag.SEQUENCE_PREFIX)

            # RELEASE_INFORMATION in title zone → remove unless preceded by number
            # or confirmed by regex (score >= 1.5)
            if (token.zone == ZONE_TITLE
                    and Tag.RELEASE_INFORMATION in token.possibilities):
                if (not cls._preceded_by_number(tokens, i)
                        and token.possibilities[Tag.RELEASE_INFORMATION].score < 1.5):
                    token.remove_possibility(Tag.RELEASE_INFORMATION)

        _preserve_episode_keywords(tokens)

    @staticmethod
    def _followed_by_metadata(tokens, idx):
        """Check if tokens after idx (skipping delimiters) start with metadata."""
        for j in range(idx + 1, len(tokens)):
            t = tokens[j]
            if len(t.content) == 1 and t.content in constant.DELIMITERS:
                continue
            # Brackets count as metadata boundary
            if t.content in constant.OPEN_BRACKETS:
                return True
            # Check for SEQUENCE_PREFIX — content types count as metadata directly
            if Tag.SEQUENCE_PREFIX in t.possibilities:
                poss = t.possibilities[Tag.SEQUENCE_PREFIX]
                if poss.descriptor in (Tag.CONTENT_TYPE, Tag.CONTENT_IDENTIFIER):
                    return True
                # Season/episode/volume need a following number
                for k in range(j + 1, len(tokens)):
                    t2 = tokens[k]
                    if len(t2.content) == 1 and t2.content in constant.DELIMITERS:
                        continue
                    return Tag.SEQUENCE_NUMBER in t2.possibilities
                return False
            # Bare SEQUENCE_NUMBER
            if Tag.SEQUENCE_NUMBER in t.possibilities:
                return True
            # Any metadata label
            for label in t.possibilities:
                if label in METADATA_LABELS:
                    return True
            return False
        return False

    @staticmethod
    def _has_following_number(tokens, idx):
        """Check if token at idx is followed by a SEQUENCE_NUMBER (skipping delimiters).
        Returns False if the number is more likely a VIDEO_RESOLUTION."""
        for j in range(idx + 1, len(tokens)):
            t = tokens[j]
            if len(t.content) == 1 and t.content in constant.DELIMITERS:
                continue
            if Tag.SEQUENCE_NUMBER not in t.possibilities:
                return False
            # If VIDEO_RESOLUTION is at least as strong, this isn't an episode number
            vr = t.possibilities.get(Tag.VIDEO_RESOLUTION)
            sn = t.possibilities.get(Tag.SEQUENCE_NUMBER)
            if vr and sn and vr.score >= sn.score:
                return False
            return True
        return False

    @staticmethod
    def _followed_by_comma_list(tokens, idx):
        """Check if text after idx contains commas before the next context delimiter or bracket."""
        comma_count = 0
        word_count = 0
        for j in range(idx + 1, len(tokens)):
            t = tokens[j]
            if t.content in constant.OPEN_BRACKETS or t.content in constant.CLOSE_BRACKETS:
                break
            if (Tag.CONTEXT_DELIMITER in t.possibilities
                    and Tag.DELIMITER not in t.possibilities):
                break  # hit a structural dash
            if t.content == constant.COMMA:
                comma_count += 1
            elif len(t.content) > 1 and t.content.isalpha():
                word_count += 1
        return comma_count >= 2 and word_count >= 3

    @staticmethod
    def _preceded_by_number(tokens, idx):
        """Check if token at idx is preceded by a number (skipping delimiters)."""
        for j in range(idx - 1, -1, -1):
            t = tokens[j]
            if len(t.content) == 1 and t.content in constant.DELIMITERS:
                continue
            return t.content.isdigit()
        return False


def _preserve_episode_keywords(tokens: list[Token]) -> None:
    for index, token in enumerate(tokens):
        bracketed = token.content in constant.CLOSE_BRACKETS and precedes_episode_title(tokens, index)
        if token.bracket_group or not (bracketed or token.possibilities.keys() & EPISODE_LABELS):
            continue
        start = _episode_title_start(tokens, index)
        if start is None:
            continue
        words = _episode_words(tokens, start)
        _interpret_title_words(words)
        if any(not word.possibilities for word in words) and (bracketed or _has_episode_marker(tokens, index)):
            _preserve_numbered_phrase(tokens, tokens.index(words[-1], start) + 1)


def _has_episode_marker(tokens: list[Token], index: int) -> bool:
    if Tag.RELEASE_VERSION in tokens[index].possibilities and index >= 2:
        index -= 2
    while index > 0 and tokens[index - 1].content in TITLE_SPACING:
        index -= 1
    if not index:
        return False
    previous = tokens[index - 1]
    prefix = previous.possibilities.get(Tag.SEQUENCE_PREFIX)
    return previous.content in constant.DASHES or bool(prefix and prefix.descriptor == Tag.EPISODE)


def _preserve_numbered_phrase(tokens: list[Token], start: int) -> None:
    following = (tokens[i] for i in range(start, len(tokens)) if tokens[i].content not in TITLE_SPACING)
    left, connector, right = (next(following, None) for _ in range(3))
    if not left or not connector or not right or Tag.SEQUENCE_RANGE not in connector.possibilities:
        return
    for number in (left, right):
        if not number.content.isdecimal() or number.possibilities.keys() - {Tag.SEQUENCE_NUMBER, Tag.FILE_INDEX}:
            return
    after = next(following, None)
    if after and after.content.casefold() == "v":
        return
    left.remove_possibility([Tag.SEQUENCE_NUMBER, Tag.FILE_INDEX])
    right.remove_possibility([Tag.SEQUENCE_NUMBER, Tag.FILE_INDEX])
    connector.remove_possibility(Tag.SEQUENCE_RANGE)


def _episode_title_start(tokens: list[Token], index: int) -> int | None:
    if tokens[index].possibilities.keys() & (BASE_METADATA_LABELS - {Tag.RELEASE_VERSION}):
        return None
    start = index + 1
    while start < len(tokens) and tokens[start].content in TITLE_SPACING:
        start += 1
    if start == index + 1 or start == len(tokens):
        return None
    if tokens[start].content in constant.DASHES:
        if start + 1 < len(tokens) and tokens[start + 1].content in TITLE_SPACING:
            return start + 2
        return None
    prefix = tokens[index - 1].possibilities.get(Tag.SEQUENCE_PREFIX) if index else None
    return start if prefix and prefix.descriptor == Tag.EPISODE else None


def _episode_words(tokens: list[Token], start: int) -> list[Token]:
    words = []
    for index in range(start, len(tokens)):
        token = tokens[index]
        if token.content in TITLE_SPACING:
            continue
        if not token.content.isalpha() or not token.possibilities.keys() <= TITLE_WORD_LABELS:
            break
        words.append(token)
    return words


def _interpret_title_words(words: list[Token]) -> None:
    for index, word in enumerate(words):
        if not word.possibilities:
            continue
        next_text = index + 1 < len(words) and words[index + 1].possibilities.keys() <= ORDINARY_WORD_LABELS
        previous_text = index > 0 and words[index - 1].possibilities.keys() <= ORDINARY_WORD_LABELS
        release = word.possibilities.get(Tag.RELEASE_INFORMATION)
        if (release and not release.score and word.content.casefold() in ENDING_WORDS
                and (next_text or (previous_text and not word.content.isupper()))):
            word.remove_possibility(Tag.RELEASE_INFORMATION)
        language = word.possibilities.get(Tag.LANGUAGE)
        if not language or language.score or not language.element:
            continue
        if (language.element.word.casefold() != word.content.casefold()
                or (next_text and len(word.content) >= MIN_LANGUAGE_NAME_LENGTH)):
            word.remove_possibility(Tag.LANGUAGE)
