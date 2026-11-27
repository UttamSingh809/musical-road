from __future__ import annotations

import pytest

from audio_musical_road.errors import UnitMismatchError
from audio_musical_road.melody.pitch import (
    hz_to_midi,
    midi_to_hz,
    nearest_midi_note,
)

MIDI_HZ_TABLE = [
    (21, 27.5000),  # A0
    (57, 220.0000),  # A3
    (60, 261.6256),  # C4
    (69, 440.0000),  # A4
    (72, 523.2511),  # C5
    (81, 880.0000),  # A5
    (108, 4186.0090),  # C8
]


@pytest.mark.parametrize(
    "midi_note,expected_hz", MIDI_HZ_TABLE, ids=[f"midi_{m}" for m, _ in MIDI_HZ_TABLE]
)
def test_midi_to_hz_table(midi_note: int, expected_hz: float) -> None:
    """Test midi_to_hz against known reference values."""
    result = midi_to_hz(midi_note)
    assert result == pytest.approx(expected_hz, rel=1e-6, abs=1e-6)


def test_hz_to_midi_round_trip() -> None:
    """Test hz_to_midi(midi_to_hz(n)) ≈ n for all notes 21..108."""
    for n in range(21, 109):
        hz = midi_to_hz(n)
        midi_back = hz_to_midi(hz)
        assert midi_back == pytest.approx(n, rel=1e-9, abs=1e-9)


def test_nearest_midi_note_rounds() -> None:
    """Test nearest_midi_note returns correct rounded values."""
    # A4 = 440 Hz -> midi 69
    assert nearest_midi_note(440.0) == 69
    # Slightly flat A4 -> still 69
    assert nearest_midi_note(438.0) == 69
    # Slightly sharp A4 -> still 69
    assert nearest_midi_note(442.0) == 69
    # C4 = 261.6256 Hz -> midi 60
    assert nearest_midi_note(261.6256) == 60
    # C5 = 523.2511 Hz -> midi 72
    assert nearest_midi_note(523.2511) == 72


def test_midi_to_hz_rejects_out_of_range() -> None:
    """Test midi_to_hz raises ValueError for out-of-range notes."""
    with pytest.raises(ValueError, match=r"midi_note must be in 0\.\.127"):
        midi_to_hz(-1)
    with pytest.raises(ValueError, match=r"midi_note must be in 0\.\.127"):
        midi_to_hz(128)


def test_hz_to_midi_rejects_non_positive() -> None:
    """Test hz_to_midi raises UnitMismatchError for non-positive frequencies."""
    with pytest.raises(UnitMismatchError):
        hz_to_midi(0.0)
    with pytest.raises(UnitMismatchError):
        hz_to_midi(-1.0)


def test_hz_to_midi_rejects_nan_inf() -> None:
    """Test hz_to_midi raises UnitMismatchError for NaN and infinity."""
    with pytest.raises(UnitMismatchError):
        hz_to_midi(float("nan"))
    with pytest.raises(UnitMismatchError):
        hz_to_midi(float("inf"))
    with pytest.raises(UnitMismatchError):
        hz_to_midi(float("-inf"))
