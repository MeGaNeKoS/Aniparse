from __future__ import annotations

import os

from aniparse.core.constant import FILE_EXTENSIONS


def split_media_extension(filename: str) -> tuple[str, str]:
    stem, suffix = os.path.splitext(filename)
    if suffix[1:].lower() in FILE_EXTENSIONS:
        return stem, suffix
    return filename, ""
