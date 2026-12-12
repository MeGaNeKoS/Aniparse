import pytest

from aniparse import parse


@pytest.mark.parametrize("text", [
    "第03", "第話", "第十二巻", "第2期", "第1回", "第03部", "第十十話", "第3話題", "第三話題", "第3話し",
])
def test_incomplete_or_unrelated_marker(text):
    title = f"Title {text}"
    assert parse(f"{title}.mkv")["series"] == [{"title": title}]


@pytest.mark.parametrize("title", ["第4話", "第十二話", "第2の扉"])
def test_quoted_title_is_not_another_episode(title):
    metadata = parse(f"Title 第03話「{title}」.mkv")
    assert metadata["series"] == [{"title": "Title", "episode": [{"number": 3, "title": title}]}]


def test_metadata_stays_out_of_episode_title():
    metadata = parse("Title 第03話（1080p） (2024).mkv")
    assert metadata["series"] == [{"title": "Title", "episode": [{"number": 3}], "year": [{"number": 2024}]}]
    assert metadata["video_resolution"] == [{"video_height": 1080, "scan_method": "p"}]
