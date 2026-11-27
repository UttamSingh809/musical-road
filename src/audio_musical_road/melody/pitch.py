from __future__ import annotations

import math

from audio_musical_road.errors import UnitMismatchError

A4_MIDI = 69
A4_HZ = 440.0


def midi_to_hz(midi_note: int) -> float:
    """Convert MIDI note number to frequency in Hz (12-TET, A4=440 Hz).

    Args:
        midi_note: MIDI note number (0-127, where 69 = A4 = 440 Hz).

    Returns:
        Frequency in Hertz (positive, finite).

    Raises:
        ValueError: If midi_note is not in 0..127.
    """
    if not (0 <= midi_note <= 127):
        raise ValueError(f"midi_note must be in 0..127, got {midi_note}")
    return A4_HZ * 2 ** ((midi_note - A4_MIDI) / 12.0)


def hz_to_midi(frequency_hz: float) -> float:
    """Convert frequency in Hz to fractional MIDI note number (12-TET, A4=440 Hz).

    Args:
        frequency_hz: Frequency in Hertz (must be positive and finite).

    Returns:
        Fractional MIDI note number (69.0 = A4 = 440 Hz).

    Raises:
        UnitMismatchError: If frequency_hz is not positive or not finite.
    """
    if not math.isfinite(frequency_hz) or frequency_hz <= 0:
        raise UnitMismatchError("frequency_hz", "positive finite", str(frequency_hz))
    return A4_MIDI + 12.0 * math.log2(frequency_hz / A4_HZ)


def nearest_midi_note(frequency_hz: float) -> int:
    """Return the nearest equal-tempered MIDI note number for a frequency.

    Args:
        frequency_hz: Frequency in Hertz (must be positive and finite).

    Returns:
        Integer MIDI note number in 0..127 (clamped).

    Note:
        This rounds the fractional MIDI number to the nearest integer.
        Use `hz_to_midi` if you need the exact fractional value.
    """
    midi = hz_to_midi(frequency_hz)
    return max(0, min(127, round(midi)))
