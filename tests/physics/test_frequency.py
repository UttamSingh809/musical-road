from __future__ import annotations

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from audio_musical_road.errors import InfeasibleFrequencyError, UnitMismatchError
from audio_musical_road.physics.frequency import (
    frequency_to_spacing,
    repetition_distance_m,
    spacing_to_frequency,
)

REFERENCE_SPEED_M_S = 50_000.0 / 3600.0  # 50 km/h in m/s
DEFAULT_GROOVE_WIDTH_M = 0.024


def test_frequency_to_spacing_known_case() -> None:
    """Test frequency_to_spacing with known values.
    f=400, v=50/3.6, w=0.024, k=1.0 -> s = v/f - w = 13.888.../400 - 0.024 = 0.010722...
    """
    frequency_hz = 400.0
    speed_m_s = REFERENCE_SPEED_M_S
    groove_width_m = DEFAULT_GROOVE_WIDTH_M
    expected_spacing = speed_m_s / frequency_hz - groove_width_m

    result = frequency_to_spacing(frequency_hz, speed_m_s, groove_width_m)
    assert abs(result - expected_spacing) < 1e-9


def test_spacing_to_frequency_known_case() -> None:
    """Test spacing_to_frequency as inverse of frequency_to_spacing."""
    spacing_m = 0.010722222222222222
    groove_width_m = DEFAULT_GROOVE_WIDTH_M
    speed_m_s = REFERENCE_SPEED_M_S
    expected_frequency = speed_m_s / (spacing_m + groove_width_m)

    result = spacing_to_frequency(spacing_m, groove_width_m, speed_m_s)
    assert abs(result - expected_frequency) < 1e-9


@given(
    frequency_hz=st.floats(
        min_value=100.0, max_value=4000.0, allow_nan=False, allow_infinity=False
    ),
    speed_m_s=st.floats(min_value=5.0, max_value=30.0, allow_nan=False, allow_infinity=False),
    groove_width_m=st.floats(min_value=0.01, max_value=0.1, allow_nan=False, allow_infinity=False),
)
@settings(max_examples=200, deadline=None)
def test_round_trip_f_to_s_to_f(
    frequency_hz: float, speed_m_s: float, groove_width_m: float
) -> None:
    """Test round-trip: spacing_to_frequency(frequency_to_spacing(f)) ≈ f."""
    # Only test feasible cases where spacing > 0
    try:
        spacing = frequency_to_spacing(frequency_hz, speed_m_s, groove_width_m)
    except InfeasibleFrequencyError:
        return
    if spacing <= 0:
        return
    frequency_back = spacing_to_frequency(spacing, groove_width_m, speed_m_s)
    assert frequency_back == pytest.approx(frequency_hz, rel=1e-9, abs=1e-9)


@given(
    spacing_m=st.floats(min_value=0.005, max_value=0.5, allow_nan=False, allow_infinity=False),
    speed_m_s=st.floats(min_value=5.0, max_value=30.0, allow_nan=False, allow_infinity=False),
    groove_width_m=st.floats(min_value=0.01, max_value=0.1, allow_nan=False, allow_infinity=False),
)
@settings(max_examples=200, deadline=None)
def test_round_trip_s_to_f_to_s(spacing_m: float, speed_m_s: float, groove_width_m: float) -> None:
    """Test round-trip: frequency_to_spacing(spacing_to_frequency(s)) ≈ s."""
    frequency = spacing_to_frequency(spacing_m, groove_width_m, speed_m_s)
    spacing_back = frequency_to_spacing(frequency, speed_m_s, groove_width_m)
    assert spacing_back == pytest.approx(spacing_m, rel=1e-9, abs=1e-9)


def test_repetition_distance_is_s_plus_w() -> None:
    """Test that repetition_distance_m returns spacing + width."""
    spacing_m = 0.05
    groove_width_m = 0.024
    expected = spacing_m + groove_width_m

    result = repetition_distance_m(spacing_m, groove_width_m)
    assert result == pytest.approx(expected, rel=1e-9, abs=1e-9)


def test_calibration_factor_scales_frequency_linearly() -> None:
    """Test that doubling calibration factor doubles frequency at constant s, w, v."""
    spacing_m = 0.05
    groove_width_m = 0.024
    speed_m_s = REFERENCE_SPEED_M_S

    freq_k1 = spacing_to_frequency(spacing_m, groove_width_m, speed_m_s, calibration_factor=1.0)
    freq_k2 = spacing_to_frequency(spacing_m, groove_width_m, speed_m_s, calibration_factor=2.0)

    assert freq_k2 == pytest.approx(2.0 * freq_k1, rel=1e-9, abs=1e-9)


def test_frequency_to_spacing_raises_when_spacing_non_positive() -> None:
    """Test InfeasibleFrequencyError when v/f <= w (using infeasible melody values).
    MIDI 108 (C8) ≈ 4186 Hz, 50 km/h, width 24mm:
    v/f = 13.888.../4186 ≈ 0.0033 < 0.024 -> spacing negative
    """
    frequency_hz = 4186.0  # C8
    speed_m_s = REFERENCE_SPEED_M_S
    groove_width_m = DEFAULT_GROOVE_WIDTH_M

    with pytest.raises(InfeasibleFrequencyError) as exc_info:
        frequency_to_spacing(frequency_hz, speed_m_s, groove_width_m)

    assert exc_info.value.frequency_hz == frequency_hz
    assert exc_info.value.speed_m_s == speed_m_s
    assert exc_info.value.width_m == groove_width_m


@pytest.mark.parametrize("bad_value", [float("nan"), float("inf"), float("-inf")])
def test_frequency_to_spacing_rejects_non_finite_frequency(bad_value: float) -> None:
    """Test UnitMismatchError for non-finite frequency_hz."""
    with pytest.raises(UnitMismatchError):
        frequency_to_spacing(bad_value, REFERENCE_SPEED_M_S, DEFAULT_GROOVE_WIDTH_M)


@pytest.mark.parametrize("bad_value", [float("nan"), float("inf"), float("-inf")])
def test_frequency_to_spacing_rejects_non_finite_speed(bad_value: float) -> None:
    """Test UnitMismatchError for non-finite speed_m_s."""
    with pytest.raises(UnitMismatchError):
        frequency_to_spacing(440.0, bad_value, DEFAULT_GROOVE_WIDTH_M)


@pytest.mark.parametrize("bad_value", [float("nan"), float("inf"), float("-inf")])
def test_frequency_to_spacing_rejects_non_finite_width(bad_value: float) -> None:
    """Test UnitMismatchError for non-finite groove_width_m."""
    with pytest.raises(UnitMismatchError):
        frequency_to_spacing(440.0, REFERENCE_SPEED_M_S, bad_value)


@pytest.mark.parametrize("bad_value", [0.0, -1.0])
def test_frequency_to_spacing_rejects_non_positive_speed(bad_value: float) -> None:
    """Test UnitMismatchError for non-positive speed_m_s."""
    with pytest.raises(UnitMismatchError):
        frequency_to_spacing(440.0, bad_value, DEFAULT_GROOVE_WIDTH_M)


@pytest.mark.parametrize("bad_value", [0.0, -1.0])
def test_frequency_to_spacing_rejects_non_positive_width(bad_value: float) -> None:
    """Test UnitMismatchError for non-positive groove_width_m."""
    with pytest.raises(UnitMismatchError):
        frequency_to_spacing(440.0, REFERENCE_SPEED_M_S, bad_value)


@pytest.mark.parametrize("bad_value", [0.0, -1.0])
def test_frequency_to_spacing_rejects_non_positive_frequency(bad_value: float) -> None:
    """Test UnitMismatchError for non-positive frequency_hz."""
    with pytest.raises(UnitMismatchError):
        frequency_to_spacing(bad_value, REFERENCE_SPEED_M_S, DEFAULT_GROOVE_WIDTH_M)


@pytest.mark.parametrize("bad_value", [0.0, -1.0])
def test_spacing_to_frequency_rejects_non_positive_spacing(bad_value: float) -> None:
    """Test UnitMismatchError for non-positive spacing_m."""
    with pytest.raises(UnitMismatchError):
        spacing_to_frequency(bad_value, DEFAULT_GROOVE_WIDTH_M, REFERENCE_SPEED_M_S)


@pytest.mark.parametrize("bad_value", [float("nan"), float("inf"), float("-inf")])
def test_spacing_to_frequency_rejects_non_finite_spacing(bad_value: float) -> None:
    """Test UnitMismatchError for non-finite spacing_m."""
    with pytest.raises(UnitMismatchError):
        spacing_to_frequency(bad_value, DEFAULT_GROOVE_WIDTH_M, REFERENCE_SPEED_M_S)


@pytest.mark.parametrize("bad_value", [0.0, -1.0])
def test_spacing_to_frequency_rejects_non_positive_width(bad_value: float) -> None:
    """Test UnitMismatchError for non-positive groove_width_m."""
    with pytest.raises(UnitMismatchError):
        spacing_to_frequency(0.05, bad_value, REFERENCE_SPEED_M_S)


@pytest.mark.parametrize("bad_value", [0.0, -1.0])
def test_spacing_to_frequency_rejects_non_positive_speed(bad_value: float) -> None:
    """Test UnitMismatchError for non-positive speed_m_s."""
    with pytest.raises(UnitMismatchError):
        spacing_to_frequency(0.05, DEFAULT_GROOVE_WIDTH_M, bad_value)


@pytest.mark.parametrize("bad_value", [float("nan"), float("inf"), float("-inf")])
def test_spacing_to_frequency_rejects_non_finite_inputs(bad_value: float) -> None:
    """Test UnitMismatchError for non-finite width and speed."""
    with pytest.raises(UnitMismatchError):
        spacing_to_frequency(0.05, DEFAULT_GROOVE_WIDTH_M, bad_value)
    with pytest.raises(UnitMismatchError):
        spacing_to_frequency(0.05, bad_value, REFERENCE_SPEED_M_S)


@pytest.mark.parametrize("bad_value", [0.0, -1.0])
def test_repetition_distance_rejects_non_positive_spacing(bad_value: float) -> None:
    """Test UnitMismatchError for non-positive spacing_m."""
    with pytest.raises(UnitMismatchError):
        repetition_distance_m(bad_value, DEFAULT_GROOVE_WIDTH_M)


@pytest.mark.parametrize("bad_value", [0.0, -1.0])
def test_repetition_distance_rejects_non_positive_width(bad_value: float) -> None:
    """Test UnitMismatchError for non-positive groove_width_m."""
    with pytest.raises(UnitMismatchError):
        repetition_distance_m(0.05, bad_value)


@pytest.mark.parametrize("bad_value", [float("nan"), float("inf"), float("-inf")])
def test_repetition_distance_rejects_non_finite_inputs(bad_value: float) -> None:
    """Test UnitMismatchError for non-finite inputs."""
    with pytest.raises(UnitMismatchError):
        repetition_distance_m(bad_value, DEFAULT_GROOVE_WIDTH_M)
    with pytest.raises(UnitMismatchError):
        repetition_distance_m(0.05, bad_value)
