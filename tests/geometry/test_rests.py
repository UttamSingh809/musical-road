from __future__ import annotations

import pytest

from audio_musical_road.geometry.layout import compile_layout
from audio_musical_road.melody.schemas import Melody, MusicalEvent


def _two_note_melody(gap_s: float) -> Melody:
    return Melody(
        melody_id="rest_test",
        source="manual",
        events=[
            MusicalEvent(
                id="note_1",
                source="manual",
                pitch_hz=392.0,
                midi_note=67,
                start_time_s=0.0,
                duration_s=0.5,
                confidence=1.0,
                voicing_flag=True,
                edited_by_user=True,
            ),
            MusicalEvent(
                id="note_2",
                source="manual",
                pitch_hz=440.0,
                midi_note=69,
                start_time_s=0.5 + gap_s,
                duration_s=0.5,
                confidence=1.0,
                voicing_flag=True,
                edited_by_user=True,
            ),
        ],
    )


def _layout(melody: Melody, preserve_rests: bool = False):
    return compile_layout(
        melody=melody,
        speed_m_s=60.0 / 3.6,
        groove_width_m=0.024,
        depth_m=0.004,
        preserve_rests=preserve_rests,
    )


def test_packed_mode_matches_default_layout() -> None:
    melody = _two_note_melody(0.1)

    assert _layout(melody, preserve_rests=False) == _layout(melody)


def test_preserved_rest_advances_next_segment_without_changing_grooves() -> None:
    melody = _two_note_melody(0.1)
    packed = _layout(melody)
    preserved = _layout(melody, preserve_rests=True)
    gap_m = preserved.segments[1].start_chainage_m - preserved.segments[0].end_chainage_m

    assert gap_m == pytest.approx((60.0 / 3.6) * 0.1, abs=1e-9)
    assert preserved.total_length_m > packed.total_length_m
    for packed_segment, preserved_segment in zip(packed.segments, preserved.segments, strict=True):
        assert preserved_segment.repetition_distance_m == packed_segment.repetition_distance_m
        assert preserved_segment.spacing_m == packed_segment.spacing_m
        chainage_shift_m = preserved_segment.start_chainage_m - packed_segment.start_chainage_m
        for packed_groove, preserved_groove in zip(
            packed_segment.grooves, preserved_segment.grooves, strict=True
        ):
            assert preserved_groove.chainage_m == pytest.approx(
                packed_groove.chainage_m + chainage_shift_m,
                abs=1e-9,
            )
            assert preserved_groove.groove_width_m == packed_groove.groove_width_m
            assert preserved_groove.depth_m == packed_groove.depth_m
            assert preserved_groove.note_id == packed_groove.note_id
            assert preserved_groove.predicted_frequency_hz == packed_groove.predicted_frequency_hz


def test_subthreshold_gap_is_not_preserved() -> None:
    melody = _two_note_melody(0.005)

    assert _layout(melody, preserve_rests=True) == _layout(melody)
