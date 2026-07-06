from app.schemas import Segment
from app.services.segments import filter_short_segments, merge_close_segments


def test_merge_close_segments_for_same_speaker():
    segments = [
        Segment(speaker="SPEAKER_00", start=0.0, end=1.0, text="Bonjour"),
        Segment(speaker="SPEAKER_00", start=1.2, end=2.0, text="comment ca va ?"),
        Segment(speaker="SPEAKER_01", start=2.4, end=3.0, text="Tres bien."),
    ]

    merged = merge_close_segments(segments, max_gap_seconds=0.35)

    assert len(merged) == 2
    assert merged[0].speaker == "SPEAKER_00"
    assert merged[0].start == 0.0
    assert merged[0].end == 2.0
    assert merged[0].text == "Bonjour comment ca va ?"


def test_filter_short_segments_removes_noise():
    segments = [
        Segment(speaker="SPEAKER_00", start=0.0, end=0.2, text="euh"),
        Segment(speaker="SPEAKER_00", start=0.4, end=1.2, text="phrase utile"),
        Segment(speaker="SPEAKER_01", start=1.4, end=2.1, text=""),
    ]

    filtered = filter_short_segments(segments, min_seconds=0.5)

    assert filtered == [
        Segment(speaker="SPEAKER_00", start=0.4, end=1.2, text="phrase utile")
    ]
