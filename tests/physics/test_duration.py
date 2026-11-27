from __future__ import annotations

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from audio_musical_road.errors import UnitMismatchError
from audio_musical_road.physics.duration import duration_to_length

REFERENCE_SPEED_M_S = 50_000.0 / 3600.0  # 50 km/h in m/s


def test_duration_to_length_known_case() -> None:
    """Test duration_to_length with known values.
    0.5 s * 13.888... m/s ≈ 6.944... m
    """
    duration_s = 0.5
    speed_m_s = REFERENCE_SPEED_M_S
    expected_length = duration_s * speed_m_s

    result = duration_to_length(duration_s, speed_m_s)
    assert abs(result - expected_length) < 1e-9


@pytest.mark.parametrize("bad_value", [float("nan"), float("inf"), float("-inf")])
def test_duration_to_length_rejects_non_finite_duration(bad_value: float) -> None:
    """Test UnitMismatchError for non-finite duration_s."""
    with pytest.raises(UnitMismatchError):
        duration_to_length(bad_value, REFERENCE_SPEED_M_S)


@pytest.mark.parametrize("bad_value", [float("nan"), float("inf"), float("-inf")])
def test_duration_to_length_rejects_non_finite_speed(bad_value: float) -> None:
    """Test UnitMismatchError for non-finite speed_m_s."""
    with pytest.raises(UnitMismatchError):
        duration_to_length(1.0, bad_value)


@pytest.mark.parametrize("bad_value", [0.0, -1.0])
def test_duration_to_length_rejects_non_positive_duration(bad_value: float) -> None:
    """Test UnitMismatchError for non-positive duration_s."""
    with pytest.raises(UnitMismatchError):
        duration_to_length(bad_value, REFERENCE_SPEED_M_S)


@pytest.mark.parametrize("bad_value", [0.0, -1.0])
def test_duration_to_length_rejects_non_positive_speed(bad_value: float) -> None:
    """Test UnitMismatchError for non-positive speed_m_s."""
    with pytest.raises(UnitMismatchError):
        duration_to_length(1.0, bad_value)


@given(
    duration_s=st.floats(min_value=0.01, max_value=10.0, allow_nan=False, allow_infinity=False),
    speed_m_s=st.floats(min_value=1.0, max_value=50.0, allow_nan=False, allow_infinity=False),
)
@settings(max_examples=200, deadline=None)
def test_length_is_linear_in_duration(duration_s: float, speed_m_s: float) -> None:
    """Test that length is linear in duration at constant speed."""
    length1 = duration_to_length(duration_s, speed_m_s)
    length2 = duration_to_length(2.0 * duration_s, speed_m_s)
    assert length2 == pytest.approx(2.0 * length1, rel=1e-9, abs=1e-9)
