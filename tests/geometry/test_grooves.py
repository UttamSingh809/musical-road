from __future__ import annotations

import math
from pathlib import Path

import pytest

from audio_musical_road.errors import InfeasibleFrequencyError, NoteTooShortError
from audio_musical_road.geometry.grooves import generate_grooves
from audio_musical_road.melody.ingest import read_melody_csv
from audio_musical_road.physics.calibration import DEFAULT_CALIBRATION_FACTOR
from audio_musical_road.physics.units import (
    DEFAULT_GROOVE_DEPTH_M,
    DEFAULT_GROOVE_WIDTH_M,
    REFERENCE_SPEED_M_S,
)


def test_single_event_produces_expected_groove_count() -> None:
    """Test that a single event produces the expected number of grooves."""
    melody = read_melody_csv(Path("examples/reference_melody.csv"))
    event = melody.events[0]  # ref_01: C4, 0.6s

    grooves = generate_grooves(
        event=event,
        speed_m_s=REFERENCE_SPEED_M_S,
        groove_width_m=DEFAULT_GROOVE_WIDTH_M,
        depth_m=DEFAULT_GROOVE_DEPTH_M,
        start_chainage_m=0.0,
        calibration_factor=DEFAULT_CALIBRATION_FACTOR,
    )

    # Compute expected: L = v * d = 13.888... * 0.6 = 8.333... m
    # spacing = v/f - w = 13.888.../261.6256 - 0.024 = 0.02907... m
    # rep = spacing + w = 0.05307... m
    # n = floor(8.333... / 0.05307...) = 157
    expected_length = REFERENCE_SPEED_M_S * event.duration_s
    from audio_musical_road.physics.frequency import frequency_to_spacing, repetition_distance_m

    spacing = frequency_to_spacing(event.pitch_hz, REFERENCE_SPEED_M_S, DEFAULT_GROOVE_WIDTH_M)
    rep = repetition_distance_m(spacing, DEFAULT_GROOVE_WIDTH_M)
    expected_n = math.floor(expected_length / rep)

    assert len(grooves) == expected_n
    assert len(grooves) > 0


def test_first_groove_at_start_chainage() -> None:
    """Test that the first groove is at start_chainage_m."""
    melody = read_melody_csv(Path("examples/reference_melody.csv"))
    event = melody.events[0]

    grooves = generate_grooves(
        event=event,
        speed_m_s=REFERENCE_SPEED_M_S,
        groove_width_m=DEFAULT_GROOVE_WIDTH_M,
        depth_m=DEFAULT_GROOVE_DEPTH_M,
        start_chainage_m=10.5,
        calibration_factor=DEFAULT_CALIBRATION_FACTOR,
    )

    assert grooves[0].chainage_m == pytest.approx(10.5, rel=1e-9, abs=1e-9)


def test_grooves_are_evenly_spaced_within_a_segment() -> None:
    """Test that grooves are evenly spaced by repetition distance."""
    melody = read_melody_csv(Path("examples/reference_melody.csv"))
    event = melody.events[0]

    grooves = generate_grooves(
        event=event,
        speed_m_s=REFERENCE_SPEED_M_S,
        groove_width_m=DEFAULT_GROOVE_WIDTH_M,
        depth_m=DEFAULT_GROOVE_DEPTH_M,
        start_chainage_m=0.0,
        calibration_factor=DEFAULT_CALIBRATION_FACTOR,
    )

    from audio_musical_road.physics.frequency import frequency_to_spacing, repetition_distance_m

    spacing = frequency_to_spacing(event.pitch_hz, REFERENCE_SPEED_M_S, DEFAULT_GROOVE_WIDTH_M)
    rep = repetition_distance_m(spacing, DEFAULT_GROOVE_WIDTH_M)

    for i in range(1, len(grooves)):
        diff = grooves[i].chainage_m - grooves[i - 1].chainage_m
        assert diff == pytest.approx(rep, rel=1e-9, abs=1e-9)


def test_predict_frequency_equals_event_pitch_times_k() -> None:
    """Test that predicted_frequency_hz equals event.pitch_hz * calibration_factor."""
    melody = read_melody_csv(Path("examples/reference_melody.csv"))
    event = melody.events[0]

    # Test with k=1.0
    grooves_k1 = generate_grooves(
        event=event,
        speed_m_s=REFERENCE_SPEED_M_S,
        groove_width_m=DEFAULT_GROOVE_WIDTH_M,
        depth_m=DEFAULT_GROOVE_DEPTH_M,
        start_chainage_m=0.0,
        calibration_factor=1.0,
    )
    for g in grooves_k1:
        assert g.predicted_frequency_hz == pytest.approx(event.pitch_hz * 1.0, rel=1e-9)

    # Test with k=2.0
    grooves_k2 = generate_grooves(
        event=event,
        speed_m_s=REFERENCE_SPEED_M_S,
        groove_width_m=DEFAULT_GROOVE_WIDTH_M,
        depth_m=DEFAULT_GROOVE_DEPTH_M,
        start_chainage_m=0.0,
        calibration_factor=2.0,
    )
    for g in grooves_k2:
        assert g.predicted_frequency_hz == pytest.approx(event.pitch_hz * 2.0, rel=1e-9)


def test_short_note_raises_note_too_short_error() -> None:
    """Test NoteTooShortError for very short notes (duration 0.001s)."""
    import csv
    import tempfile

    with tempfile.NamedTemporaryFile(mode="w", suffix=".csv", delete=False, newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["id", "midi_note", "pitch_hz", "start_s", "duration_s"])
        # C4 at 0.001s duration - too short for any grooves at 50km/h
        # L = 13.888 * 0.001 = 0.0139 m, rep ≈ 0.053 m -> n = 0
        writer.writerow(["short_01", "60", "261.6256", "0.0", "0.001"])
        temp_path = Path(f.name)

    try:
        melody = read_melody_csv(temp_path)
        event = melody.events[0]

        with pytest.raises(NoteTooShortError) as exc_info:
            generate_grooves(
                event=event,
                speed_m_s=REFERENCE_SPEED_M_S,
                groove_width_m=DEFAULT_GROOVE_WIDTH_M,
                depth_m=DEFAULT_GROOVE_DEPTH_M,
                start_chainage_m=0.0,
                calibration_factor=DEFAULT_CALIBRATION_FACTOR,
            )

        assert exc_info.value.note_id == "short_01"
        assert exc_info.value.duration_s == pytest.approx(0.001)
        assert exc_info.value.length_m > 0
        assert exc_info.value.repetition_distance_m > 0
    finally:
        temp_path.unlink()


def test_infeasible_frequency_raises_infeasible_frequency_error() -> None:
    """Test InfeasibleFrequencyError for infeasible frequencies (C8 at 50km/h)."""
    import csv
    import tempfile

    with tempfile.NamedTemporaryFile(mode="w", suffix=".csv", delete=False, newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["id", "midi_note", "pitch_hz", "start_s", "duration_s"])
        # C8 ≈ 4186 Hz, at 50 km/h with 24mm width -> spacing < 0
        writer.writerow(["infeas_01", "108", "4186.0", "0.0", "1.0"])
        temp_path = Path(f.name)

    try:
        melody = read_melody_csv(temp_path)
        event = melody.events[0]

        with pytest.raises(InfeasibleFrequencyError) as exc_info:
            generate_grooves(
                event=event,
                speed_m_s=REFERENCE_SPEED_M_S,
                groove_width_m=DEFAULT_GROOVE_WIDTH_M,
                depth_m=DEFAULT_GROOVE_DEPTH_M,
                start_chainage_m=0.0,
                calibration_factor=DEFAULT_CALIBRATION_FACTOR,
            )

        assert exc_info.value.frequency_hz == pytest.approx(4186.0)
        assert exc_info.value.speed_m_s == pytest.approx(REFERENCE_SPEED_M_S)
        assert exc_info.value.width_m == pytest.approx(DEFAULT_GROOVE_WIDTH_M)
    finally:
        temp_path.unlink()
