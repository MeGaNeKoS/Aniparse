from aniparse.abstraction.keyword_base import ElementEntry
from aniparse.core.constant import VIDEO_DIMENSION_SEPARATOR
from aniparse.core.token_tags import Tag

DIMENSIONS = rf"(?<!\d)\d{{3,4}}{VIDEO_DIMENSION_SEPARATOR}\d{{3,4}}(?!\d)"

video_resolution = [
    ElementEntry(word='P', categories=set(), regex_dict={
        r'\d{3,4}p': {0: {Tag.VIDEO_RESOLUTION}}
    }),
    ElementEntry(word='I', categories=set(), regex_dict={
        r'\d{3,4}i': {0: {Tag.VIDEO_RESOLUTION}}
    }),
    ElementEntry(word='K', categories=set(), regex_dict={
        r'\dK': {0: {Tag.VIDEO_RESOLUTION}}
    }),
    *(
        ElementEntry(word=separator, categories=set(), regex_dict={
            DIMENSIONS: {0: {Tag.VIDEO_RESOLUTION}}
        })
        for separator in ('X', '×')
    ),
]
