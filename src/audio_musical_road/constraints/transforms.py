from __future__ import annotations

from typing import Any

from audio_musical_road.melody.pitch import midi_to_hz
from audio_musical_road.melody.schemas import Melody, MusicalEvent


def shift_event_octaves(
    melody: Melody,
    event_id: str,
    semitones: int,
) -> Melody:
    """Shift a single event by a whole number of octaves.

    Args:
        melody: The input melody.
        event_id: ID of the event to shift.
        semitones: Number of semitones to shift (must be non-zero, multiple of 12).

    Returns:
        A new Melody with the specified event shifted.

    Raises:
        ValueError: If semitones is zero, not a multiple of 12, or event not found.
    """
    if semitones == 0:
        raise ValueError("semitones must be non-zero")
    if semitones % 12 != 0:
        raise ValueError("semitones must be a multiple of 12")

    # Find the event index
    event_idx = None
    for i, event in enumerate(melody.events):
        if event.id == event_id:
            event_idx = i
            break

    if event_idx is None:
        raise ValueError(f"Event {event_id} not found in melody")

    event = melody.events[event_idx]

    if event.midi_note is None:
        raise ValueError(f"Event {event_id} has no midi_note, cannot shift octaves")

    new_midi = event.midi_note + semitones
    if not (0 <= new_midi <= 127):
        raise ValueError(f"Shifted MIDI note {new_midi} out of range [0, 127]")

    new_pitch = midi_to_hz(new_midi)

    # Create new event with updated values
    new_event = MusicalEvent(
        id=event.id,
        source=event.source,
        pitch_hz=new_pitch,
        midi_note=new_midi,
        start_time_s=event.start_time_s,
        duration_s=event.duration_s,
        confidence=event.confidence,
        voicing_flag=event.voicing_flag,
        edited_by_user=True,
    )

    # Build new events list
    new_events: list[Any] = list(melody.events)
    new_events[event_idx] = new_event

    return Melody(
        melody_id=melody.melody_id,
        source=melody.source,
        events=new_events,
        preprocessing_log=melody.preprocessing_log,
    )


def scale_event_duration(
    melody: Melody,
    event_id: str,
    factor: float,
    min_note_duration_s: float,
) -> Melody:
    """Scale the duration of a single event and shift subsequent events.

    Args:
        melody: The input melody.
        event_id: ID of the event to scale.
        factor: Scaling factor (0 < factor < 1).
        min_note_duration_s: Minimum allowed duration in seconds.

    Returns:
        A new Melody with the specified event's duration scaled.

    Raises:
        ValueError: If factor not in (0, 1), event not found, or min_note_duration_s invalid.
    """
    if not (0 < factor < 1):
        raise ValueError("factor must be in (0, 1)")
    if min_note_duration_s <= 0:
        raise ValueError("min_note_duration_s must be positive")

    # Find the event index
    event_idx = None
    for i, event in enumerate(melody.events):
        if event.id == event_id:
            event_idx = i
            break

    if event_idx is None:
        raise ValueError(f"Event {event_id} not found in melody")

    event = melody.events[event_idx]
    original_duration = event.duration_s
    new_duration = max(original_duration * factor, min_note_duration_s)
    duration_delta = original_duration - new_duration

    # Create new event with scaled duration
    new_event = MusicalEvent(
        id=event.id,
        source=event.source,
        pitch_hz=event.pitch_hz,
        midi_note=event.midi_note,
        start_time_s=event.start_time_s,
        duration_s=new_duration,
        confidence=event.confidence,
        voicing_flag=event.voicing_flag,
        edited_by_user=True,
    )

    # Build new events list
    new_events: list[Any] = list(melody.events)
    new_events[event_idx] = new_event

    # Shift all subsequent events earlier by duration_delta
    for i in range(event_idx + 1, len(new_events)):
        subsequent = new_events[i]
        new_subsequent = MusicalEvent(
            id=subsequent.id,
            source=subsequent.source,
            pitch_hz=subsequent.pitch_hz,
            midi_note=subsequent.midi_note,
            start_time_s=subsequent.start_time_s - duration_delta,
            duration_s=subsequent.duration_s,
            confidence=subsequent.confidence,
            voicing_flag=subsequent.voicing_flag,
            edited_by_user=subsequent.edited_by_user,
        )
        new_events[i] = new_subsequent

    return Melody(
        melody_id=melody.melody_id,
        source=melody.source,
        events=new_events,
        preprocessing_log=melody.preprocessing_log,
    )


def drop_event(melody: Melody, event_id: str) -> Melody:
    """Remove an event from the melody and compact the timeline.

    Args:
        melody: The input melody.
        event_id: ID of the event to drop.

    Returns:
        A new Melody with the specified event removed.

    Raises:
        ValueError: If event not found, or melody has only one event.
    """
    if len(melody.events) <= 1:
        raise ValueError("cannot drop the only event in the melody")

    # Find the event index
    event_idx = None
    for i, event in enumerate(melody.events):
        if event.id == event_id:
            event_idx = i
            break

    if event_idx is None:
        raise ValueError(f"Event {event_id} not found in melody")

    dropped_event = melody.events[event_idx]
    dropped_duration = dropped_event.duration_s

    # Build new events list without the dropped event
    new_events: list[Any] = []
    for i, event in enumerate(melody.events):
        if i == event_idx:
            continue

        if i < event_idx:
            # Events before the dropped one stay the same
            new_events.append(event)
        else:
            # Events after shift earlier by dropped duration
            new_event = MusicalEvent(
                id=event.id,
                source=event.source,
                pitch_hz=event.pitch_hz,
                midi_note=event.midi_note,
                start_time_s=event.start_time_s - dropped_duration,
                duration_s=event.duration_s,
                confidence=event.confidence,
                voicing_flag=event.voicing_flag,
                edited_by_user=event.edited_by_user,
            )
            new_events.append(new_event)

    # Mark the melody as edited
    # We need to mark at least one event as edited to show the melody changed
    # The first event in the new list gets edited_by_user=True if it wasn't already
    if new_events:
        first_event: Any = new_events[0]
        if not first_event.edited_by_user:
            new_events[0] = MusicalEvent(
                id=first_event.id,
                source=first_event.source,
                pitch_hz=first_event.pitch_hz,
                midi_note=first_event.midi_note,
                start_time_s=first_event.start_time_s,
                duration_s=first_event.duration_s,
                confidence=first_event.confidence,
                voicing_flag=first_event.voicing_flag,
                edited_by_user=True,
            )

    return Melody(
        melody_id=melody.melody_id,
        source=melody.source,
        events=new_events,
        preprocessing_log=melody.preprocessing_log,
    )
