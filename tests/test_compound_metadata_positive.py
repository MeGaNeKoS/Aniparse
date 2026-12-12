import pytest

from aniparse import parse


@pytest.mark.parametrize("tags, metadata", [
    ("[XviD]", {"video_term": ["XviD"]}),
    ("[DivX5.2.1]", {"video_term": ["DivX5.2.1"]}),
    ("[HeVc]", {"video_term": ["HeVc"]}),
    ("[HDR10]", {"video_term": ["HDR10"]}),
    ("[VP9]", {"video_term": ["VP9"]}),
    ("[MPEG4]", {"video_term": ["MPEG4"]}),
    ("[EAC3]", {"audio_term": ["EAC3"]}),
    ("[BDRip]", {"source": ["BDRip"]}),
    ("[AACx2][FLACx3][Subx2]", {"audio_term": ["AAC", "FLAC"], "subs_term": ["Sub"]}),
    ("[AACX264]", {"audio_term": ["AAC"], "video_term": ["X264"]}),
    (
        "[1080px264]",
        {"video_resolution": [{"video_height": 1080, "scan_method": "p"}], "video_term": ["x264"]},
    ),
])
def test_compound_metadata_on_numbered_episode(tags, metadata):
    name = f"Show - 03 {tags}.mkv"
    parsed = parse(name)
    parsed.pop("_confidence")
    assert parsed == {
        "file_name": name,
        "file_extension": "mkv",
        "series": [{"title": "Show", "episode": [{"number": 3}]}],
        **metadata,
    }


def test_movie_metadata_preserves_audio_channels_without_count_suffixes():
    name = "Kotonoha no Niwa (BD 1280x720 AVC AACx3 [5.1+2.0+2.0] Subx3).mp4"
    parsed = parse(name)
    parsed.pop("_confidence")
    assert parsed == {
        "file_name": name,
        "file_extension": "mp4",
        "series": [{"title": "Kotonoha no Niwa"}],
        "source": ["BD"],
        "video_resolution": [{"video_height": 720, "video_width": 1280}],
        "video_term": ["AVC"],
        "audio_term": ["AAC", "5.1", "2.0"],
        "subs_term": ["Sub"],
    }
