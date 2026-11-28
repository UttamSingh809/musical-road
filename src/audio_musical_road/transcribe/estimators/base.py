from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol, runtime_checkable

import numpy as np

"""Base types and protocol for pitch estimators.

This module defines the PitchTrack dataclass and the Estimator protocol
that all pitch estimators must implement.
"""


@dataclass(frozen=True)
class PitchTrack:
    """Frame-wise fundamental frequency track from a pitch estimator.

    Attributes:
        f0_hz: Fundamental frequency in Hz for each frame. NaN for unvoiced frames.
        voiced_flag: Boolean array indicating voiced (True) or unvoiced (False) frames.
        voiced_prob: Probability of voicing for each frame in [0, 1].
        frame_times_s: Time in seconds for each frame (strictly increasing).
        hop_length: Hop length in samples used for estimation.
        sr_hz: Sample rate in Hz.
        estimator_name: Name of the estimator (e.g., "pyin").
        estimator_version: Version string of the estimator library.
        parameters: Dictionary of estimator configuration parameters.

    Invariant (validated in __post_init__):
        - All arrays have the same length.
        - frame_times_s is strictly increasing.
        - voiced_flag.dtype == bool.
        - voiced_prob values are in [0, 1].
        - f0_hz is NaN or 0 wherever voiced_flag is False.
    """

    f0_hz: np.ndarray
    voiced_flag: np.ndarray
    voiced_prob: np.ndarray
    frame_times_s: np.ndarray
    hop_length: int
    sr_hz: int
    estimator_name: str
    estimator_version: str
    parameters: dict[str, float | int | str]

    def __post_init__(self) -> None:
        # Validate array lengths
        n = len(self.f0_hz)
        for name, arr in [
            ("voiced_flag", self.voiced_flag),
            ("voiced_prob", self.voiced_prob),
            ("frame_times_s", self.frame_times_s),
        ]:
            if len(arr) != n:
                raise ValueError(
                    f"All arrays must have the same length: f0_hz has {n}, {name} has {len(arr)}"
                )

        # Validate frame_times_s is strictly increasing
        if not np.all(np.diff(self.frame_times_s) > 0):
            raise ValueError("frame_times_s must be strictly increasing")

        # Validate voiced_flag dtype
        if self.voiced_flag.dtype != np.bool_:
            raise ValueError("voiced_flag must have dtype bool")

        # Validate voiced_prob range
        if np.any(self.voiced_prob < 0) or np.any(self.voiced_prob > 1):
            raise ValueError("voiced_prob must be in [0, 1]")

        # Validate f0_hz is NaN or 0 for unvoiced frames
        unvoiced = ~self.voiced_flag
        if np.any(~np.isnan(self.f0_hz[unvoiced]) & (self.f0_hz[unvoiced] != 0)):
            raise ValueError("f0_hz must be NaN or 0 for unvoiced frames (voiced_flag=False)")


@runtime_checkable
class Estimator(Protocol):
    """Protocol for pitch estimators.

    All estimators must implement the estimate method with this signature.
    """

    def estimate(
        self,
        samples: np.ndarray,
        sr_hz: int,
        hop_length: int = 512,
    ) -> PitchTrack:
        """Estimate fundamental frequency from audio samples.

        Args:
            samples: Mono audio samples as float32 in [-1, 1].
            sr_hz: Sample rate in Hz.
            hop_length: Hop length in samples.

        Returns:
            PitchTrack with frame-wise F0, voicing, and probabilities.
        """
        ...


def get_estimator(name: str) -> Estimator:
    """Get an estimator by name.

    Args:
        name: Estimator name (e.g., "pyin").

    Returns:
        Estimator instance.

    Raises:
        ValueError: If estimator name is unknown.
    """
    from audio_musical_road.transcribe.registry import get_estimator as _get_estimator

    return _get_estimator(name)
