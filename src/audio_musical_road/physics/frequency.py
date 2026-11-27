from __future__ import annotations

import math

from audio_musical_road.errors import InfeasibleFrequencyError, UnitMismatchError
from audio_musical_road.physics.calibration import DEFAULT_CALIBRATION_FACTOR


def frequency_to_spacing(
    frequency_hz: float,
    speed_m_s: float,
    groove_width_m: float,
    calibration_factor: float = DEFAULT_CALIBRATION_FACTOR,
) -> float:
    """Return clear spacing s such that f = k*v/(s+w).

    Equation: s = k*v/f - w. All quantities SI.

    Args:
        frequency_hz: Target excitation frequency in Hz (must be positive and finite).
        speed_m_s: Vehicle speed in m/s (must be positive and finite).
        groove_width_m: Groove width in m (must be positive and finite).
        calibration_factor: Dimensionless calibration factor k (default 1.0).

    Returns:
        Clear spacing s in metres (strictly positive).

    Raises:
        InfeasibleFrequencyError: If computed spacing <= 0 (i.e., v/f <= w/k).
        UnitMismatchError: If any input is non-finite or non-positive where required.
    """
    # Validate inputs
    if not math.isfinite(frequency_hz) or frequency_hz <= 0:
        raise UnitMismatchError("frequency_hz", "positive finite", str(frequency_hz))
    if not math.isfinite(speed_m_s) or speed_m_s <= 0:
        raise UnitMismatchError("speed_m_s", "positive finite", str(speed_m_s))
    if not math.isfinite(groove_width_m) or groove_width_m <= 0:
        raise UnitMismatchError("groove_width_m", "positive finite", str(groove_width_m))
    if not math.isfinite(calibration_factor) or calibration_factor <= 0:
        raise UnitMismatchError("calibration_factor", "positive finite", str(calibration_factor))

    # s = k*v/f - w
    spacing_m = calibration_factor * speed_m_s / frequency_hz - groove_width_m

    if spacing_m <= 0.0:
        raise InfeasibleFrequencyError(frequency_hz, speed_m_s, groove_width_m)

    return spacing_m


def spacing_to_frequency(
    spacing_m: float,
    groove_width_m: float,
    speed_m_s: float,
    calibration_factor: float = DEFAULT_CALIBRATION_FACTOR,
) -> float:
    """Return f = k*v/(s+w).

    Args:
        spacing_m: Clear spacing between grooves in m (must be positive and finite).
        groove_width_m: Groove width in m (must be positive and finite).
        speed_m_s: Vehicle speed in m/s (must be positive and finite).
        calibration_factor: Dimensionless calibration factor k (default 1.0).

    Returns:
        Excitation frequency in Hz.

    Raises:
        UnitMismatchError: If any input is non-finite or non-positive where required.
    """
    if not math.isfinite(spacing_m) or spacing_m <= 0:
        raise UnitMismatchError("spacing_m", "positive finite", str(spacing_m))
    if not math.isfinite(groove_width_m) or groove_width_m <= 0:
        raise UnitMismatchError("groove_width_m", "positive finite", str(groove_width_m))
    if not math.isfinite(speed_m_s) or speed_m_s <= 0:
        raise UnitMismatchError("speed_m_s", "positive finite", str(speed_m_s))
    if not math.isfinite(calibration_factor) or calibration_factor <= 0:
        raise UnitMismatchError("calibration_factor", "positive finite", str(calibration_factor))

    return calibration_factor * speed_m_s / (spacing_m + groove_width_m)


def repetition_distance_m(spacing_m: float, groove_width_m: float) -> float:
    """Return s + w (repetition distance / pitch).

    Args:
        spacing_m: Clear spacing between grooves in m (must be positive and finite).
        groove_width_m: Groove width in m (must be positive and finite).

    Returns:
        Repetition distance in metres.

    Raises:
        UnitMismatchError: If any input is non-finite or non-positive where required.
    """
    if not math.isfinite(spacing_m) or spacing_m <= 0:
        raise UnitMismatchError("spacing_m", "positive finite", str(spacing_m))
    if not math.isfinite(groove_width_m) or groove_width_m <= 0:
        raise UnitMismatchError("groove_width_m", "positive finite", str(groove_width_m))

    return spacing_m + groove_width_m
