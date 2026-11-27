from __future__ import annotations

import pytest

from audio_musical_road.errors import UnitMismatchError
from audio_musical_road.physics.units import (
    kmh_to_m_s,
    m_s_to_kmh,
    mm_to_m,
)


def test_kmh_to_m_s_returns_m_s() -> None:
    """50 km/h -> 13.888... m/s within 1e-9."""
    result = kmh_to_m_s(50.0)
    expected = 50.0 / 3.6
    assert abs(result - expected) < 1e-9


def test_m_s_to_kmh_returns_kmh() -> None:
    """13.888... m/s -> 50 km/h within 1e-9."""
    result = m_s_to_kmh(50.0 / 3.6)
    assert abs(result - 50.0) < 1e-9


def test_speed_over_frequency_has_dimension_length() -> None:
    """v=50 km/h, f=400 Hz; v_m_s / f_hz has dimension m."""
    v_m_s = kmh_to_m_s(50.0)  # m/s
    f_hz = 400.0  # 1/s
    result = v_m_s / f_hz  # (m/s)/(1/s) = m
    expected = (50.0 / 3.6) / 400.0
    assert abs(result - expected) < 1e-9


def test_speed_times_duration_has_dimension_length() -> None:
    """v=13.888... m/s, d=0.5 s; v_m_s * d_s has dimension m."""
    v_m_s = kmh_to_m_s(50.0)  # m/s
    d_s = 0.5  # s
    result = v_m_s * d_s  # (m/s)*s = m
    expected = (50.0 / 3.6) * 0.5
    assert abs(result - expected) < 1e-9


def test_unit_helper_rejects_non_finite() -> None:
    """kmh_to_m_s(nan) raises UnitMismatchError."""
    with pytest.raises(UnitMismatchError):
        kmh_to_m_s(float("nan"))


def test_unit_helper_rejects_inf() -> None:
    """mm_to_m(inf) raises UnitMismatchError."""
    with pytest.raises(UnitMismatchError):
        mm_to_m(float("inf"))
