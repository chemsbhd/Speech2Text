from app.schemas import Segment


def overlap_seconds(a_start: float, a_end: float, b_start: float, b_end: float) -> float:
    """Calcule la durée de chevauchement entre deux intervalles audio."""
    return max(0.0, min(a_end, b_end) - max(a_start, b_start))


def assign_speakers(
    transcription_segments: list[Segment],
    speaker_segments: list[Segment],
) -> list[Segment]:
    """Attribue à chaque segment transcrit le speaker qui se chevauche le plus."""
    if not transcription_segments:
        return []
    if not speaker_segments:
        return [
            Segment(speaker="SPEAKER_00", start=segment.start, end=segment.end, text=segment.text)
            for segment in transcription_segments
        ]

    assigned: list[Segment] = []
    for transcript_segment in transcription_segments:
        best_speaker = max(
            speaker_segments,
            key=lambda speaker_segment: overlap_seconds(
                transcript_segment.start,
                transcript_segment.end,
                speaker_segment.start,
                speaker_segment.end,
            ),
        )
        assigned.append(
            Segment(
                speaker=best_speaker.speaker,
                start=transcript_segment.start,
                end=transcript_segment.end,
                text=transcript_segment.text.strip(),
            )
        )
    return assigned


def filter_short_segments(segments: list[Segment], min_seconds: float) -> list[Segment]:
    """Supprime les segments trop courts ou sans texte exploitable."""
    return [
        segment
        for segment in segments
        if segment.end - segment.start >= min_seconds and segment.text.strip()
    ]


def merge_close_segments(segments: list[Segment], max_gap_seconds: float) -> list[Segment]:
    """Fusionne deux segments voisins lorsqu'ils appartiennent au même speaker."""
    if not segments:
        return []

    ordered = sorted(segments, key=lambda segment: (segment.start, segment.end))
    merged: list[Segment] = [ordered[0]]

    for segment in ordered[1:]:
        previous = merged[-1]
        gap = segment.start - previous.end
        if segment.speaker == previous.speaker and gap <= max_gap_seconds:
            merged[-1] = Segment(
                speaker=previous.speaker,
                start=previous.start,
                end=max(previous.end, segment.end),
                text=f"{previous.text.rstrip()} {segment.text.lstrip()}".strip(),
            )
        else:
            merged.append(segment)

    return merged


def build_transcript(segments: list[Segment]) -> str:
    """Construit une transcription texte lisible depuis les segments structurés."""
    lines = []
    for segment in segments:
        lines.append(
            f"{segment.speaker} [{segment.start:.2f}s - {segment.end:.2f}s]: {segment.text}"
        )
    return "\n".join(lines)
