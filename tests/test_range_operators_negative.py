from aniparse import ParserConfig, parse


def test_replaced_total_operator_stays_in_episode_title():
    config = ParserConfig(range_total={"SUR"}, range_separator={":"}, range_connectors={"ET"})
    metadata = parse("Show - 01 of 12.mkv", config=config)
    assert metadata["series"] == [{"title": "Show", "episode": [{"number": 1, "title": "of 12"}]}]


def test_ampersand_stays_in_series_title():
    metadata = parse("Dragon Ball Z Movies 8 & 10 [720p].mkv")
    assert metadata["series"] == [{"title": "Dragon Ball Z Movies 8 & 10"}]


def test_plus_keeps_all_audio_terms():
    metadata = parse("Show - 01 [AAC 5.1+2.0].mkv")
    assert metadata["series"] == [{"title": "Show", "episode": [{"number": 1}]}]
    assert metadata["audio_term"] == ["AAC", "5.1", "2.0"]
