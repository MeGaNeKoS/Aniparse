from aniparse.output_schemas import Metadata, SequenceNumber, SeriesInfo
from tests.conftest import Fixture

media_filenames = [
    Fixture(
        metadata=Metadata(
            file_name=f"Monster - 01.{extension}",
            file_extension=extension.lower(),
            series=[SeriesInfo(title="Monster", episode=[SequenceNumber(number=1)])],
        ),
        strict=True,
    )
    for extension in ("mkv", "mp4", "MP4", "m4v", "m2ts", "3gp", "webm", "mov", "flv", "avi")
]

media_filenames.append(Fixture(
    metadata=Metadata(
        file_name="Monster - 01 - Arrival.mp4",
        file_extension="mp4",
        series=[SeriesInfo(title="Monster", episode=[SequenceNumber(number=1, title="Arrival")])],
    ),
    strict=True,
))

pipe_filenames = [
    Fixture(
        metadata=Metadata(
            file_name=f"Example - 01 {languages}.mkv",
            file_extension="mkv",
            language=["ENG", "JPN"],
            series=[SeriesInfo(title="Example", episode=[SequenceNumber(number=1)])],
        ),
        strict=True,
    )
    for languages in ("[ENG|JPN]", "(ENG|JPN)", "[ENG | JPN]")
]

pipe_filenames.extend([
    Fixture(
        metadata=Metadata(
            file_name="Example (Arc A | Arc B) - 01.mkv",
            file_extension="mkv",
            series=[
                SeriesInfo(title="Example", episode=[SequenceNumber(number=1)]),
                SeriesInfo(title="Arc A"),
                SeriesInfo(title="Arc B"),
            ],
        ),
        strict=True,
    ),
    Fixture(
        metadata=Metadata(
            file_name="Example | Another Name - 01.mkv",
            file_extension="mkv",
            series=[
                SeriesInfo(title="Example", episode=[SequenceNumber(number=1)]),
                SeriesInfo(title="Another Name"),
            ],
        ),
        strict=True,
    ),
])


media_filenames.extend(
    Fixture(
        metadata=Metadata(
            file_name=f"Monster - 01 - Hello.World.{extension}",
            file_extension=extension,
            series=[SeriesInfo(title="Monster", episode=[SequenceNumber(number=1, title="Hello.World")])],
        ),
        strict=True,
    )
    for extension in ("mkv", "mp4")
)
