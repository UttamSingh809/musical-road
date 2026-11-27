from __future__ import annotations

import pytest

from audio_musical_road.melody.schemas import Melody, MusicalEvent


def test_valid_event_constructs() -> None:
    """Test that a valid MusicalEvent can be constructed."""
    event = MusicalEvent(
        id="test_01",
        source="manual",
        pitch_hz=440.0,
        midi_note=69,
        start_time_s=0.0,
        duration_s=1.0,
        confidence=1.0,
        voicing_flag=True,
        edited_by_user=True,
    )
    assert event.id == "test_01"
    assert event.pitch_hz == 440.0


def test_event_rejects_zero_pitch() -> None:
    """Test that pitch_hz=0 is rejected."""
    with pytest.raises(ValueError, match="Input should be greater than 0"):
        MusicalEvent(
            id="test",
            source="manual",
            pitch_hz=0.0,
            midi_note=None,
            start_time_s=0.0,
            duration_s=1.0,
            confidence=1.0,
            voicing_flag=True,
            edited_by_user=True,
        )


def test_event_rejects_negative_duration() -> None:
    """Test that negative duration is rejected."""
    with pytest.raises(ValueError, match="Input should be greater than 0"):
        MusicalEvent(
            id="test",
            source="manual",
            pitch_hz=440.0,
            midi_note=None,
            start_time_s=0.0,
            duration_s=-0.5,
            confidence=1.0,
            voicing_flag=True,
            edited_by_user=True,
        )


def test_event_rejects_confidence_above_one() -> None:
    """Test that confidence > 1 is rejected."""
    with pytest.raises(ValueError, match="Input should be less than or equal to 1"):
        MusicalEvent(
            id="test",
            source="manual",
            pitch_hz=440.0,
            midi_note=None,
            start_time_s=0.0,
            duration_s=1.0,
            confidence=1.5,
            voicing_flag=True,
            edited_by_user=True,
        )


def test_melody_rejects_empty_events() -> None:
    """Test that Melody with empty events list is rejected."""
    with pytest.raises(ValueError, match="List should have at least 1 item"):
        Melody(
            schema_version="1.0",
            melody_id="test",
            source="manual",
            events=[],
        )


def test_melody_rejects_overlapping_notes() -> None:
    """Test that overlapping notes are rejected."""
    event1 = MusicalEvent(
        id="note_1",
        source="manual",
        pitch_hz=440.0,
        midi_note=69,
        start_time_s=0.0,
        duration_s=1.0,
        confidence=1.0,
        voicing_flag=True,
        edited_by_user=True,
    )
    event2 = MusicalEvent(
        id="note_2",
        source="manual",
        pitch_hz=493.88,
        midi_note=71,
        start_time_s=0.5,  # Overlaps with note_1 (ends at 1.0)
        duration_s=1.0,
        confidence=1.0,
        voicing_flag=True,
        edited_by_user=True,
    )
    with pytest.raises(ValueError, match="Temporal overlap"):
        Melody(
            schema_version="1.0",
            melody_id="test",
            source="manual",
            events=[event1, event2],
        )


def test_melody_accepts_adjacent_notes() -> None:
    """Test that adjacent notes (end == start) are accepted."""
    event1 = MusicalEvent(
        id="note_1",
        source="manual",
        pitch_hz=440.0,
        midi_note=69,
        start_time_s=0.0,
        duration_s=1.0,
        confidence=1.0,
        voicing_flag=True,
        edited_by_user=True,
    )
    event2 = MusicalEvent(
        id="note_2",
        source="manual",
        pitch_hz=493.88,
        midi_note=71,
        start_time_s=1.0,  # Exactly at end of note_1
        duration_s=1.0,
        confidence=1.0,
        voicing_flag=True,
        edited_by_user=True,
    )
    melody = Melody(
        schema_version="1.0",
        melody_id="test",
        source="manual",
        events=[event1, event2],
    )
    assert len(melody.events) == 2


def test_melody_rejects_unsorted_start_times() -> None:
    """Test that unsorted start times are rejected."""
    event1 = MusicalEvent(
        id="note_1",
        source="manual",
        pitch_hz=440.0,
        midi_note=69,
        start_time_s=1.0,
        duration_s=1.0,
        confidence=1.0,
        voicing_flag=True,
        edited_by_user=True,
    )
    event2 = MusicalEvent(
        id="note_2",
        source="manual",
        pitch_hz=493.88,
        midi_note=71,
        start_time_s=0.0,  # Earlier than note_1
        duration_s=1.0,
        confidence=1.0,
        voicing_flag=True,
        edited_by_user=True,
    )
    with pytest.raises(ValueError, match=r"start_time_s.*<.*previous event"):
        Melody(
            schema_version="1.0",
            melody_id="test",
            source="manual",
            events=[event1, event2],
        )


def test_melody_rejects_midi_pitch_mismatch() -> None:
    """Test that MIDI/pitch mismatch is rejected with both values in message."""
    # midi_note=69 implies 440.0 Hz, but pitch_hz=442.0
    event = MusicalEvent(
        id="note_1",
        source="manual",
        pitch_hz=442.0,
        midi_note=69,
        start_time_s=0.0,
        duration_s=1.0,
        confidence=1.0,
        voicing_flag=True,
        edited_by_user=True,
    )
    with pytest.raises(ValueError) as exc_info:
        Melody(
            schema_version="1.0",
            melody_id="test",
            source="manual",
            events=[event],
        )
    # Check error message contains both values
    error_msg = str(exc_info.value)
    assert "69" in error_msg
    assert "442.0" in error_msg
    assert "440.0" in error_msg


def test_melody_accepts_midi_note_none() -> None:
    """Test that midi_note=None is accepted without pitch validation."""
    event = MusicalEvent(
        id="note_1",
        source="manual",
        pitch_hz=440.0,
        midi_note=None,
        start_time_s=0.0,
        duration_s=1.0,
        confidence=1.0,
        voicing_flag=True,
        edited_by_user=True,
    )
    melody = Melody(
        schema_version="1.0",
        melody_id="test",
        source="manual",
        events=[event],
    )
    assert len(melody.events) == 1
    assert melody.events[0].midi_note is None


def test_melody_validates_all_events_midi_pitch_consistency() -> None:
    """Test that all events with midi_note are validated."""
    event1 = MusicalEvent(
        id="note_1",
        source="manual",
        pitch_hz=440.0,
        midi_note=69,
        start_time_s=0.0,
        duration_s=1.0,
        confidence=1.0,
        voicing_flag=True,
        edited_by_user=True,
    )
    event2 = MusicalEvent(
        id="note_2",
        source="manual",
        pitch_hz=880.0,
        midi_note=81,  # A5 = 880 Hz
        start_time_s=1.0,
        duration_s=1.0,
        confidence=1.0,
        voicing_flag=True,
        edited_by_user=True,
    )
    melody = Melody(
        schema_version="1.0",
        melody_id="test",
        source="manual",
        events=[event1, event2],
    )
    assert len(melody.events) == 2


def test_melody_total_duration_property() -> None:
    """Test that total duration can be computed from events."""
    event1 = MusicalEvent(
        id="note_1",
        source="manual",
        pitch_hz=440.0,
        midi_note=69,
        start_time_s=0.0,
        duration_s=0.5,
        confidence=1.0,
        voicing_flag=True,
        edited_by_user=True,
    )
    event2 = MusicalEvent(
        id="note_2",
        source="manual",
        pitch_hz=493.88,
        midi_note=71,
        start_time_s=0.5,
        duration_s=1.0,
        confidence=1.0,
        voicing_flag=True,
        edited_by_user=True,
    )
    melody = Melody(
        schema_version="1.0",
        melody_id="test",
        source="manual",
        events=[event1, event2],
    )
    total_duration = melody.events[-1].start_time_s + melody.events[-1].duration_s
    assert total_duration == 1.5
