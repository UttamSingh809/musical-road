from __future__ import annotations

import pytest

from audio_musical_road.constraints.transforms import (
    drop_event,
    scale_event_duration,
    shift_event_octaves,
)
from audio_musical_road.melody.schemas import Melody, MusicalEvent


def make_test_melody() -> Melody:
    """Create a test melody with 4 events."""
    events = [
        MusicalEvent(
            id="note_01",
            source="manual",
            pitch_hz=261.626,  # C4
            midi_note=60,
            start_time_s=0.0,
            duration_s=0.5,
            confidence=1.0,
            voicing_flag=True,
            edited_by_user=False,
        ),
        MusicalEvent(
            id="note_02",
            source="manual",
            pitch_hz=329.628,  # E4
            midi_note=64,
            start_time_s=0.5,
            duration_s=0.5,
            confidence=1.0,
            voicing_flag=True,
            edited_by_user=False,
        ),
        MusicalEvent(
            id="note_03",
            source="manual",
            pitch_hz=392.000,  # G4
            midi_note=67,
            start_time_s=1.0,
            duration_s=0.5,
            confidence=1.0,
            voicing_flag=True,
            edited_by_user=False,
        ),
        MusicalEvent(
            id="note_04",
            source="manual",
            pitch_hz=523.251,  # C5
            midi_note=72,
            start_time_s=1.5,
            duration_s=0.5,
            confidence=1.0,
            voicing_flag=True,
            edited_by_user=False,
        ),
    ]
    return Melody(
        melody_id="test",
        source="manual",
        events=events,
    )


class TestShiftEventOctaves:
    def test_shift_octaves_updates_pitch_and_midi(self) -> None:
        """Test that shifting octaves updates pitch_hz and midi_note."""
        melody = make_test_melody()
        new_melody = shift_event_octaves(melody, "note_02", -12)

        # Find the shifted event
        event = next(e for e in new_melody.events if e.id == "note_02")
        assert event.midi_note == 52  # 64 - 12
        assert event.pitch_hz == pytest.approx(164.814, rel=1e-3)  # E3

    def test_shift_octaves_does_not_change_timing(self) -> None:
        """Test that shifting octaves doesn't change start_time_s or duration_s."""
        melody = make_test_melody()
        new_melody = shift_event_octaves(melody, "note_02", -12)

        event = next(e for e in new_melody.events if e.id == "note_02")
        assert event.start_time_s == 0.5
        assert event.duration_s == 0.5

    def test_shift_octaves_rejects_non_multiple_of_12(self) -> None:
        """Test that shifting by non-multiple of 12 raises ValueError."""
        melody = make_test_melody()
        with pytest.raises(ValueError, match="must be a multiple of 12"):
            shift_event_octaves(melody, "note_02", -6)

    def test_shift_octaves_rejects_zero(self) -> None:
        """Test that shifting by 0 raises ValueError."""
        melody = make_test_melody()
        with pytest.raises(ValueError, match="must be non-zero"):
            shift_event_octaves(melody, "note_02", 0)

    def test_shift_octaves_sets_edited_by_user(self) -> None:
        """Test that shifting sets edited_by_user=True on the event."""
        melody = make_test_melody()
        assert not melody.events[1].edited_by_user

        new_melody = shift_event_octaves(melody, "note_02", -12)
        event = next(e for e in new_melody.events if e.id == "note_02")
        assert event.edited_by_user is True

    def test_shift_octaves_does_not_mutate_input(self) -> None:
        """Test that input melody is not mutated."""
        melody = make_test_melody()
        original_midi = melody.events[1].midi_note
        original_pitch = melody.events[1].pitch_hz

        shift_event_octaves(melody, "note_02", -12)

        assert melody.events[1].midi_note == original_midi
        assert melody.events[1].pitch_hz == original_pitch


class TestScaleEventDuration:
    def test_scale_duration_shifts_later_events(self) -> None:
        """Test that scaling duration shifts later events' start times."""
        melody = make_test_melody()
        new_melody = scale_event_duration(melody, "note_02", 0.5, 0.1)

        # note_02 duration should be 0.5 * 0.5 = 0.25, but min is 0.1
        event2 = next(e for e in new_melody.events if e.id == "note_02")
        assert event2.duration_s == pytest.approx(0.25)

        # note_03 should shift earlier by 0.25s
        event3 = next(e for e in new_melody.events if e.id == "note_03")
        assert event3.start_time_s == pytest.approx(1.0 - 0.25)  # 0.75

    def test_scale_duration_respects_minimum(self) -> None:
        """Test that scaled duration respects minimum."""
        melody = make_test_melody()
        # Scale by 0.1 would give 0.05, but min is 0.1
        new_melody = scale_event_duration(melody, "note_02", 0.1, 0.1)

        event2 = next(e for e in new_melody.events if e.id == "note_02")
        assert event2.duration_s == pytest.approx(0.1)

    def test_scale_duration_rejects_factor_above_one(self) -> None:
        """Test that factor > 1 raises ValueError."""
        melody = make_test_melody()
        with pytest.raises(ValueError, match="factor must be in"):
            scale_event_duration(melody, "note_02", 1.5, 0.1)

    def test_scale_duration_rejects_factor_below_zero(self) -> None:
        """Test that factor <= 0 raises ValueError."""
        melody = make_test_melody()
        with pytest.raises(ValueError, match="factor must be in"):
            scale_event_duration(melody, "note_02", 0.0, 0.1)
        with pytest.raises(ValueError, match="factor must be in"):
            scale_event_duration(melody, "note_02", -0.1, 0.1)

    def test_scale_duration_does_not_mutate_input(self) -> None:
        """Test that input melody is not mutated."""
        melody = make_test_melody()
        original_duration = melody.events[1].duration_s
        original_start = melody.events[2].start_time_s

        scale_event_duration(melody, "note_02", 0.5, 0.1)

        assert melody.events[1].duration_s == original_duration
        assert melody.events[2].start_time_s == original_start


class TestDropEvent:
    def test_drop_event_removes_and_compacts_timeline(self) -> None:
        """Test that dropping an event removes it and compacts timeline."""
        melody = make_test_melody()
        new_melody = drop_event(melody, "note_02")

        # Should have 3 events now
        assert len(new_melody.events) == 3

        # note_02 should be gone
        ids = [e.id for e in new_melody.events]
        assert "note_02" not in ids

        # note_03 should shift earlier by note_02's duration (0.5s)
        event3 = next(e for e in new_melody.events if e.id == "note_03")
        assert event3.start_time_s == pytest.approx(1.0 - 0.5)  # 0.5

        # note_04 should also shift earlier
        event4 = next(e for e in new_melody.events if e.id == "note_04")
        assert event4.start_time_s == pytest.approx(1.5 - 0.5)  # 1.0

    def test_drop_event_rejects_last_remaining(self) -> None:
        """Test that dropping the last remaining event raises ValueError."""
        # Create a melody with only 1 event
        melody = Melody(
            melody_id="test",
            source="manual",
            events=[
                MusicalEvent(
                    id="note_01",
                    source="manual",
                    pitch_hz=440.0,
                    midi_note=69,
                    start_time_s=0.0,
                    duration_s=0.5,
                    confidence=1.0,
                    voicing_flag=True,
                    edited_by_user=False,
                ),
            ],
        )
        with pytest.raises(ValueError, match="cannot drop the only event"):
            drop_event(melody, "note_01")

    def test_drop_event_does_not_mutate_input(self) -> None:
        """Test that input melody is not mutated."""
        melody = make_test_melody()
        original_len = len(melody.events)
        original_starts = [e.start_time_s for e in melody.events]

        drop_event(melody, "note_02")

        assert len(melody.events) == original_len
        for i, e in enumerate(melody.events):
            assert e.start_time_s == original_starts[i]


class TestAllTransformsPreserveInvariants:
    def test_shift_octaves_preserves_melody_invariants(self) -> None:
        """Test that shift_event_octaves preserves Melody invariants."""
        melody = make_test_melody()
        new_melody = shift_event_octaves(melody, "note_02", -12)

        # Should pass model validation
        Melody.model_validate(new_melody.model_dump())

    def test_scale_duration_preserves_melody_invariants(self) -> None:
        """Test that scale_event_duration preserves Melody invariants."""
        melody = make_test_melody()
        new_melody = scale_event_duration(melody, "note_02", 0.5, 0.1)

        # Should pass model validation
        Melody.model_validate(new_melody.model_dump())

    def test_drop_event_preserves_melody_invariants(self) -> None:
        """Test that drop_event preserves Melody invariants."""
        melody = make_test_melody()
        new_melody = drop_event(melody, "note_02")

        # Should pass model validation
        Melody.model_validate(new_melody.model_dump())

    def test_all_transforms_round_trip_validation(self) -> None:
        """Test that all transforms produce valid Melody objects."""
        melody = make_test_melody()

        # Shift up
        m1 = shift_event_octaves(melody, "note_01", 12)
        Melody.model_validate(m1.model_dump())

        # Shift down
        m2 = shift_event_octaves(melody, "note_04", -24)
        Melody.model_validate(m2.model_dump())

        # Scale
        m3 = scale_event_duration(melody, "note_02", 0.5, 0.1)
        Melody.model_validate(m3.model_dump())

        # Drop
        m4 = drop_event(melody, "note_02")
        Melody.model_validate(m4.model_dump())
