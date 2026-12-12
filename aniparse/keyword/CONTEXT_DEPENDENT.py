from aniparse.core.token_tags import Tag
from aniparse.abstraction.keyword_base import ElementEntry

LOCALIZED_TERMS = {
    **dict.fromkeys((
        '简体中文', '簡體中文', '繁体中文', '繁體中文', '简中', '簡中', '繁中',
        '简日双语', '簡日雙語', '繁日双语', '繁日雙語', '中日双语', '中日雙語',
        '简繁双语', '簡繁雙語', '简繁中文', '簡繁中文', '日本語', '日语', '日語',
    ), Tag.LANGUAGE),
    **dict.fromkeys((
        '中文字幕', '简体中文字幕', '簡體中文字幕', '繁体中文字幕', '繁體中文字幕',
        '简体字幕', '簡體字幕', '繁体字幕', '繁體字幕', '简繁字幕', '簡繁字幕',
        '双语字幕', '雙語字幕', '中日双语字幕', '中日雙語字幕', '简日双语字幕', '簡日雙語字幕',
        '繁日双语字幕', '繁日雙語字幕', '简繁内封', '簡繁內封', '简繁内嵌', '簡繁內嵌',
        '内封字幕', '內封字幕', '内嵌字幕', '內嵌字幕', '日本語字幕',
    ), Tag.SUBS_TERM),
}

context_dependent_prefix = [
    *(ElementEntry(word=word, categories={Tag.CONTEXT_DEPENDENT}) for word in LOCALIZED_TERMS),
    ElementEntry(word='THE', categories={Tag.CONTEXT_DEPENDENT}),
    ElementEntry(word='PART', categories={Tag.CONTEXT_DEPENDENT}, regex_dict={
        r'PART(\d+)': {
            0: {Tag.CONTENT_IDENTIFIER},
            1: {Tag.SEQUENCE_NUMBER},
        },
    }),
    ElementEntry(word='+', categories={Tag.CONTEXT_DEPENDENT}),
    ElementEntry(word='&', categories={Tag.CONTEXT_DEPENDENT}),
]