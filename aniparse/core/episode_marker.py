from __future__ import annotations

import re
import unicodedata
from typing import Iterator

from aniparse.core.constant import DASHES

EPISODE_PREFIX = "第"
_KANJI_DIGIT = "[一二三四五六七八九]"
_KANJI_NUMBER = (
    rf"(?=[一二三四五六七八九千百十])(?:{_KANJI_DIGIT}?千)?"
    rf"(?:{_KANJI_DIGIT}?百)?(?:{_KANJI_DIGIT}?十)?{_KANJI_DIGIT}?"
)
_NUMBER = rf"[0-9０-９]+(?:[.．][0-9０-９]+)?|[〇零一二三四五六七八九]{{1,4}}|{_KANJI_NUMBER}"
_RANGE = rf"[{re.escape(DASHES)}~～〜]"
EPISODE_MARKER = re.compile(
    rf"{EPISODE_PREFIX}[\s_]*(?P<number>{_NUMBER})"
    rf"(?:[\s_]*(?P<separator>{_RANGE})[\s_]*(?P<second>{EPISODE_PREFIX}[\s_]*)?(?P<last>{_NUMBER}))?"
    r"[\s_]*(?P<suffix>[話话])(?=$|[\W_]|[vV]\d)"
)
MARKER_RANGE = re.compile(rf"[\s_]*(?P<separator>{_RANGE})[\s_]*")


def marker_spans(filename: str) -> Iterator[tuple[int, int]]:
    for marker in EPISODE_MARKER.finditer(filename):
        yield marker.start(), marker.start() + len(EPISODE_PREFIX)
        yield marker.span("number")
        if marker.group("last"):
            yield marker.span("separator")
            if marker.group("second"):
                yield marker.start("second"), marker.start("second") + len(EPISODE_PREFIX)
            yield marker.span("last")
        yield marker.span("suffix")


def decimal_episode_number(number: str) -> str:
    if number[0].isdecimal():
        return number.replace("．", ".")
    total = 0
    digits = 0
    for char in number:
        value = int(unicodedata.numeric(char))
        if value < 10:
            digits = digits * 10 + value
        else:
            total += (digits or 1) * value
            digits = 0
    return str(total + digits)
