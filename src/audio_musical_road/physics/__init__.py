from __future__ import annotations

"""Pure, deterministic physics primitives. SI units only."""

# ruff: noqa: E402
from audio_musical_road.physics.calibration import (
    DEFAULT_CALIBRATION_FACTOR,
    CalibrationParameters,
)
from audio_musical_road.physics.duration import duration_to_length
from audio_musical_road.physics.frequency import (
    frequency_to_spacing,
    repetition_distance_m,
    spacing_to_frequency,
)

__all__ = [
    "DEFAULT_CALIBRATION_FACTOR",
    "CalibrationParameters",
    "duration_to_length",
    "frequency_to_spacing",
    "repetition_distance_m",
    "spacing_to_frequency",
]
