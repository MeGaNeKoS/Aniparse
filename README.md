# Aniparse

Aniparse turns anime filenames into structured metadata. It combines keywords, filename patterns and nearby context to decide whether a number belongs to a title, an episode, a season or another field.

Based on [Anitomy](https://github.com/erengy/anitomy).

## Installation

Aniparse requires Python 3.11 or newer and targets [stable Python branches](https://devguide.python.org/versions/) that receive bug fixes or security fixes at release time.

```sh
python -m pip install aniparse
```

## Usage

```python
from aniparse import parse

name = "[TaigaSubs]_Toradora!_(2008)_-_01v2_-_Tiger_and_Dragon_[1280x720_H.264_FLAC][1234ABCD].mkv"
result = parse(name)
print(result["series"][0])
print(result["video_resolution"])
```

```text
{'title': 'Toradora!', 'year': [{'number': 2008}], 'episode': [{'number': 1, 'release_version': '2', 'title': 'Tiger and Dragon'}]}
[{'video_height': 720, 'video_width': 1280}]
```

`parse()` returns a dictionary or `None` for empty input. Missing fields are omitted. Reuse an `Aniparse` instance to parse many filenames with the same library, keywords, rules or configuration.

### Paths and alternative titles

```python
from aniparse import parse

print(parse(path="Toradora!/Season 1/01 - Tiger and Dragon.mkv")["series"])
print(parse("01 - Tiger and Dragon.mkv", folder="Toradora!/Season 1")["series"])
print(parse("A Show (Another Show | Alias) - 01 [ENG|JPN].mkv")["series"])
```

`path` accepts Windows and Unix separators. Explicit `filename` and `folder` arguments take precedence over the corresponding parts of `path`. Folder names supply missing title, season, year and type information. Closer folders take priority.

A pipe between titles, as in `A Show | Alias`, adds another entry to `series`. Empty segments are ignored. The first nonempty segment keeps the file extension and any subtitle tags. A blank name or a name containing only pipes and spaces returns `None`.

The parser also recognizes grouped alternatives like `(Another Show | Alias)`. A language list such as `[ENG|JPN]` stays in `language`.

### Japanese episode markers

```python
from aniparse import parse

print(parse("[字幕组] 進撃の巨人 第03話 [1080p].mkv")["series"][0])
print(parse("進撃の巨人 第十三話「旅立ち」.mkv")["series"][0])
print(parse("進撃の巨人 第01話～第12話.mkv")["series"][0])
```

```text
{'title': '進撃の巨人', 'episode': [{'number': 3}]}
{'title': '進撃の巨人', 'episode': [{'number': 13, 'title': '旅立ち'}]}
{'title': '進撃の巨人', 'episode': [{'start': {'number': 1}, 'end': {'number': 12}}]}
```

### Fractional episodes and track labels

```python
from aniparse import parse

item = parse("[E] Show S02E12.5 [1080p][AACx2][日本語][简体中文字幕].mkv")
print(item["series"][0])
print(item["release_group"], item["audio_term"], item["language"], item["subs_term"])
```

```text
{'title': 'Show', 'season': [{'number': 2}], 'episode': [{'number': 12.5}]}
['E'] ['AAC'] ['日本語'] ['简体中文字幕']
```

`Fate Zero OVA3.5` gives the title `Fate Zero`, type `ova` and episode `3.5`. In `Show SP3v2`, episode 3 has version 2. An explicit catalog entry can keep `Fate Zero OVA3.5` together as a title.

`AACx2` describes two audio tracks. The parser returns the codec once. A label such as `日本語` can also be an episode title. In `第12話「日本語」`, the quotes keep it in the title.

### Subtitle files

For `Show.S02E03.ja.forced.srt`, the parser returns `language=["ja"]` and `subs_term=["forced"]`. It preserves tags such as `en-US`, `es-419` and `zh-Hans-CN` and recognizes `forced`, `sdh` and `cc` before subtitle extensions including `.srt`, `.ass`, `.vtt` and `.ttml`. A title such as `Show - 03 - Forced.srt` keeps `Forced` as the episode title.

## Supplying a title library

In `Beyblade X 55 - Advance Bey Time Shift`, the number could be part of the series title. If you know the titles in your library, pass them to `titles`. No custom rule is required.

```python
from aniparse import Aniparse

parser = Aniparse(titles=["Beyblade X", "Mob Psycho 100"])
name = "[HnY] Beyblade X 55 - Advance Bey Time Shift v4.mkv"
print(parser.parse(name)["series"][0])
print(parser.parse("Mob.Psycho.100.07.-.Arrival.mkv")["series"][0])
```

```text
{'title': 'Beyblade X', 'episode': [{'number': 55, 'release_version': '4', 'title': 'Advance Bey Time Shift'}]}
{'title': 'Mob Psycho 100', 'episode': [{'number': 7, 'title': 'Arrival'}]}
```

Pass an iterable of nonempty strings. `Aniparse` indexes it once. The default title rule looks for a complete name after any leading file index or release group. It tries the full name, including a possible final number, before treating that number as an episode. Spaces, underscores and dots can separate words.

A listed name can include literal punctuation or words that also describe a release. With `titles=["Mezzo(DSA)"]`, the parser reads `Mezzo(DSA)S01E03.mkv` as season 1, episode 3 of `Mezzo(DSA)`. A complete title also helps separate attached markers such as `E03` in `Re:ZEROE03.mkv`.

The match adds evidence for the title and an adjacent episode number, including a fraction such as `55.5`. It leaves other interpretations available. It cannot skip words or bracketed metadata to join distant tokens. For example, `Beyblade X` does not match `Beyblade New X 55`.

### Using a provider

Pass a `WordListProvider` directly to `titles` if you already have a library. The provider should yield `ElementEntry` objects tagged with `Tag.SERIES_TITLE`.

```python
from aniparse import ElementEntry, InMemoryWordListProvider, Tag, parse

library = InMemoryWordListProvider()
library.add_word(ElementEntry("Beyblade X", {Tag.SERIES_TITLE}))
name = "[HnY] Beyblade X 55 - Advance Bey Time Shift v4.mkv"
print(parse(name, titles=library)["series"][0])
```

Title lookup requests `fuzzy=False` even when fuzzy keyword matching is enabled. `InMemoryWordListProvider` ignores case and accents. A custom provider controls its own normalization.

### Custom keywords

`wordlist_provider` accepts a `WordListManager`. Start with `WordListManager.with_defaults()` to extend the included keywords, or `WordListManager()` to supply the entire collection yourself.

```python
from aniparse import Aniparse, ElementEntry, InMemoryWordListProvider, Tag, WordListManager

words = WordListManager.with_defaults()
groups = InMemoryWordListProvider()
groups.add_word(ElementEntry("MyGroup", {Tag.RELEASE_GROUP}))
words.add_provider("groups", groups)
parser = Aniparse(wordlist_provider=words)
print(parser.parse("[MyGroup] Toradora! - 01 [1080p].mkv")["release_group"])
```

The default title rule also accepts titles registered on the manager. An entry with only `Tag.SERIES_TITLE` and no regex is a catalog entry. Aniparse checks it against the complete leading title and skips it during fuzzy keyword searches. Direct calls to `provider.find()` still honor your fuzzy settings.

## Custom parsing rules

Supply rule classes to `rules` on `parse()` or `Aniparse`. A `PossibilityRule` proposes interpretations for tokens. A `ScoreRule` adjusts existing scores. Custom rules run after the defaults in their respective phase, in the order supplied. Each filename, alternative title and folder segment uses the same configuration.

### Matching a release format with a regex

This rule targets the illustrated group format. It leaves `Beyblade X - 55 - Advance` to the default rules because the number already has a separator on both sides. Each capture selects tokens by its character offsets in `parser.filename`. The default rules still handle the release group and version.

```python
import re

from aniparse import Aniparse, PossibilityRule, Tag


class GroupEpisodeRule(PossibilityRule):
    pattern = re.compile(r"\[HnY\] (.+?) (\d+)( - )(.+?)(?: v\d+)?\.mkv", re.IGNORECASE)

    @classmethod
    def apply(cls, parser):
        match = cls.pattern.fullmatch(parser.filename)
        if not match or match[1].endswith(" -"):
            return
        tags = [Tag.SERIES_TITLE, Tag.SEQUENCE_NUMBER, Tag.DELIMITER, Tag.SEQUENCE_TITLE]
        for group, tag in enumerate(tags, 1):
            for token in parser.get_matched_tokens_range(*match.span(group)):
                token.add_possibility(tag, base_score=2.0)


name = "[HnY] Beyblade X 55 - Advance Bey Time Shift v4.mkv"
parser = Aniparse(rules=[GroupEpisodeRule])
print(parser.parse(name)["series"][0])
```

To replace both sets of default rules, pass `use_default_rules=False` with your rule classes. Tokenization, keyword lookup, resolution and output assembly still run. The default title rule that uses `titles` is disabled too.

```python
from aniparse import PossibilityRule, Tag, parse


class WholeTitle(PossibilityRule):
    @classmethod
    def apply(cls, parser):
        for token in parser.tokens:
            token.add_possibility(Tag.SERIES_TITLE, base_score=1.0)


print(parse("Show 01.mkv", rules=[WholeTitle], use_default_rules=False)["series"])
```

### Scoring and debugging

`add_possibility` keeps the strongest base score for each category on a token. `add_score` adjusts a category that already exists.

A `ScoreRule` with `descriptorType = Tag.EPISODE` runs on `E` in `S02E03`. Use `Tag.SEQUENCE_PREFIX` to include both `S` and `E`. The same distinction applies to `token.get_score()`, `token.add_score()` and `token.remove_possibility()`. Removing `Tag.SERIES_TITLE` leaves an episode title alone. Removing `Tag.TITLE` clears either kind of title on that token. Calling `remove_possibility()` with no arguments clears all candidates. An empty list leaves them unchanged.

Custom scorers run in registration order for each candidate. Removing a candidate skips its remaining scorers. Read `parser.tokens.lookup_possibilities` again after changing candidates to get a fresh view in filename order.

For a library where episodes usually have two digits, you can give those numbers a small bonus.

```python
from aniparse import ScoreRule, Tag, parse


class PreferTwoDigitEpisodes(ScoreRule):
    descriptorType = Tag.SEQUENCE_NUMBER

    @classmethod
    def apply(cls, token, tokens):
        if token.content.isdecimal() and len(token.content) == 2:
            token.add_score(cls.categoryType, 0.25)


name = "[HnY] Beyblade X 55 - Advance Bey Time Shift v4.mkv"
result = parse(name, titles=["Beyblade X"], rules=[PreferTwoDigitEpisodes], debug=True)
number = next(t for t in result["_debug"]["tokens"] if t["content"] == "55")
print(number["category"], number["possibilities"])
```

The example raises the episode score for `55` from `1.25` to `1.5`. The title candidate still has a score of `0.5`. With `debug=True`, each token in `_debug["tokens"]` includes its content, resolved category and competing scores.

`_confidence` is the mean gap between the two highest scores on each token with candidates. A missing second score counts as zero. The value can exceed 1. It measures score separation across the primary filename and does not estimate the probability that the result is correct. Resolution also uses context to break ties and prefer recognized metadata.

## Output structure

Fields appear at the top level unless listed under `SeriesInfo`.

| Key | Type | Description |
|---|---|---|
| `file_name` | `str` | Original input filename |
| `folder_name` | `str` | Folder used for context |
| `_confidence` | `float` | Average score margin |
| `_debug` | `dict` | Token details when `debug=True` |
| `other` | `list[str]` | Other recognized terms |
| `unknown` | `list[str]` | Unclassified text |
| `file_extension` | `str` | File extension |
| `file_checksum` | `str` | CRC32 checksum (e.g. `1234ABCD`) |
| `file_index` | `int` | File index number |
| `series` | `list[SeriesInfo]` | Series metadata (title, episodes, seasons, etc.) |
| `audio_term` | `list[str]` | Audio codec terms (FLAC, AAC, etc.) |
| `video_term` | `list[str]` | Video codec terms (H.264, x265, etc.) |
| `video_resolution` | `list[VideoResolution]` | Resolution info (height, width, scan method) |
| `source` | `list[str]` | Source terms (Blu-ray, WEB-DL, etc.) |
| `release_group` | `list[str]` | Release group names |
| `release_information` | `list[str]` | Release info (BATCH, REMASTER, etc.) |
| `release_version` | `list[str]` | Version strings |
| `language` | `list[str]` | Language tags |
| `subs_term` | `list[str]` | Subtitle terms (Subbed, Hardsub, etc.) |
| `device_compatibility` | `list[str]` | Device compatibility tags |

Each `SeriesInfo` describes one title.

| Key | Type | Description |
|---|---|---|
| `title` | `str` | Series title |
| `type` | `str` | Series type (OVA, Movie, TV, Special, etc.) |
| `year` | `list[Sequence]` | Year(s) |
| `season` | `list[Sequence]` | Season number(s) |
| `episode` | `list[Sequence]` | Episode number(s), with optional `title`, `release_version`, `part` |
| `volume` | `list[Sequence]` | Volume number(s) |
| `content_type` | `list[Sequence]` | Content type (NCOP, NCED, PV, etc.) with optional `identifier` |

Episode, season and volume entries support ranges (`start` and `end`), totals (`number` and `total` for "X of Y"), and alternatives. In `01 & 03`, each episode has its own entry. In `01-03`, a shared title belongs to the range. A version on one endpoint applies to that endpoint only. The file's `release_version` list keeps all version labels in order.

### Saving and loading metadata

Use `Metadata.from_dict()` to load a parsed dictionary or decoded JSON. Calling `to_dict()` keeps the metadata, including `folder_name`, range titles and alternatives. It omits empty optional fields and the runtime values `_confidence` and `_debug`.

```python
from aniparse import Metadata, parse

parsed = parse("Show - 01v2-03v3 (11-13) - Arrival.mkv")
episodes = Metadata.from_dict(parsed).series[0].episode[0]
print(episodes.start.release_version, episodes.end.release_version, episodes.title)
print(episodes.alternative[0].start.number, episodes.alternative[0].end.number)
```

```text
2 3 Arrival
11 13
```

## Configuration

Pass `config=ParserConfig(fuzzy=True)` to `Aniparse` or `parse()` to enable approximate keyword matching. Each configuration has its own settings.

| Attribute | Type | Default | Description |
|---|---|---|---|
| `year_min` | `int` | `1900` | Minimum valid year |
| `year_max` | `int` | `2099` | Maximum valid year |
| `range_total` | `set[str]` | `{"of"}` | Connectors for "X of Y" patterns |
| `range_separator` | `set[str]` | `{"-", "~", "&", "+"}` | Range delimiters |
| `range_connectors` | `set[str]` | `{"&", "+"}` | Connectors for multiple numbers |
| `ordinal_suffixes` | `tuple[str, ...]` | `("st", "nd", "rd", "th")` | Numeric ordinal suffixes |
| `ordinals` | `dict[str, str]` | English ordinals from first to ninth | Ordinal words and their numbers |
| `fuzzy` | `bool` | `False` | Enable fuzzy keyword matching |
| `fuzzy_threshold` | `float` | `0.8` | Fuzzy match threshold |

## Known limitations

A number in a filename can have several valid meanings. A bare `009-1` may look like episode numbers. A title library or a rule scoped to a release format can help.

A bare `5.1` can describe audio channels. Use an episode prefix such as `E5.1` to identify a fractional episode. Unquoted language labels can also be part of a title, especially when there is no clear episode number or metadata group.

## License

*Aniparse* is licensed under the [Mozilla Public License 2.0](https://www.mozilla.org/en-US/MPL/2.0/FAQ/).
