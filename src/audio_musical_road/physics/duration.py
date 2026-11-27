from __future__ import annotations

import math

from audio_musical_road.errors import UnitMismatchError


def duration_to_length(duration_s: float, speed_m_s: float) -> float:
    """Return L = v * d.

    Args:
        duration_s: Duration in seconds (must be positive and finite).
        speed_m_s: Speed in m/s (must be positive and finite).

    Returns:
        Length in metres.

    Raises:
        UnitMismatchError: If any input is non-finite or non-positive where required.
    """
    if not math.isfinite(duration_s) or duration_s <= 0:
        raise UnitMismatchError("duration_s", "positive finite", str(duration_s))
    if not math.isfinite(speed_m_s) or speed_m_s <= 0:
        raise UnitMismatchError("speed_m_s", "positive finite", str(speed_m_s))

    return speed_m_s * duration_s
