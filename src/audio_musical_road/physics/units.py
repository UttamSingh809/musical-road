from __future__ import annotations

import math

from audio_musical_road.errors import UnitMismatchError

M_PER_MM = 0.001
MM_PER_M = 1000.0

M_PER_KM = 1000.0
KM_PER_M = 0.001

M_S_PER_KMH = 1.0 / 3.6
KMH_PER_M_S = 3.6

S_PER_MS = 0.001
MS_PER_S = 1000.0

HZ_PER_KHZ = 1000.0
KHZ_PER_HZ = 0.001

# Reference speed for CSV-writer determinism tests, not canonical layout acceptance.
# The canonical acceptance speed is 60 km/h (SPEC F4). At 50 km/h the C4-C5
# reference melody is infeasible under the 30 mm floor; this constant remains
# for regression coverage of the CSV writer.
REFERENCE_SPEED_M_S = 50_000.0 / 3600.0
DEFAULT_GROOVE_WIDTH_M = 0.024
DEFAULT_GROOVE_DEPTH_M = 0.004


def _assert_finite(value: float, quantity: str) -> None:
    if not math.isfinite(value):
        raise UnitMismatchError(quantity, "finite", "non-finite")


def kmh_to_m_s(speed_kmh: float) -> float:
    """Convert speed from km/h to m/s.

    Args:
        speed_kmh: Speed in kilometres per hour.

    Returns:
        Speed in metres per second.
    """
    _assert_finite(speed_kmh, "speed_kmh")
    return speed_kmh * M_S_PER_KMH


def m_s_to_kmh(speed_m_s: float) -> float:
    """Convert speed from m/s to km/h.

    Args:
        speed_m_s: Speed in metres per second.

    Returns:
        Speed in kilometres per hour.
    """
    _assert_finite(speed_m_s, "speed_m_s")
    return speed_m_s * KMH_PER_M_S


def mm_to_m(length_mm: float) -> float:
    """Convert length from millimetres to metres.

    Args:
        length_mm: Length in millimetres.

    Returns:
        Length in metres.
    """
    _assert_finite(length_mm, "length_mm")
    return length_mm * M_PER_MM


def m_to_mm(length_m: float) -> float:
    """Convert length from metres to millimetres.

    Args:
        length_m: Length in metres.

    Returns:
        Length in millimetres.
    """
    _assert_finite(length_m, "length_m")
    return length_m * MM_PER_M


def ms_to_s(duration_ms: float) -> float:
    """Convert duration from milliseconds to seconds.

    Args:
        duration_ms: Duration in milliseconds.

    Returns:
        Duration in seconds.
    """
    _assert_finite(duration_ms, "duration_ms")
    return duration_ms * S_PER_MS


def s_to_ms(duration_s: float) -> float:
    """Convert duration from seconds to milliseconds.

    Args:
        duration_s: Duration in seconds.

    Returns:
        Duration in milliseconds.
    """
    _assert_finite(duration_s, "duration_s")
    return duration_s * MS_PER_S
