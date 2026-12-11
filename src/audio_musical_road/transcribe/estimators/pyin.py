from __future__ import annotations

from importlib.metadata import version

import librosa
import numpy as np

from audio_musical_road.transcribe.estimators.base import PitchTrack
from audio_musical_road.transcribe.registry import register_estimator

"""pYIN pitch estimator using librosa."""


class PyinEstimator:
    """pYIN fundamental frequency estimator."""

    def estimate(
        self,
        samples: np.ndarray,
        sr_hz: int,
        hop_length: int = 512,
        fmin_hz: float = 65.0,
        fmax_hz: float = 2093.0,
    ) -> PitchTrack:
        """Estimate F0 using librosa.pyin.

        Args:
            samples: Mono audio samples as float32 in [-1, 1].
            sr_hz: Sample rate in Hz.
            hop_length: Hop length in samples.
            fmin_hz: Minimum frequency in Hz.
            fmax_hz: Maximum frequency in Hz.

        Returns:
            PitchTrack with frame-wise F0, voicing, and probabilities.
        """
        f0, voiced_flag, voiced_prob = librosa.pyin(
            samples,
            fmin=fmin_hz,
            fmax=fmax_hz,
            sr=sr_hz,
            hop_length=hop_length,
        )

        # librosa.pyin returns f0 with NaN for unvoiced frames
        # voiced_flag is boolean, voiced_prob is in [0, 1]
        frame_times_s = librosa.times_like(
            f0,
            sr=sr_hz,
            hop_length=hop_length,
        )

        return PitchTrack(
            f0_hz=f0.astype(np.float32),
            voiced_flag=voiced_flag.astype(np.bool_),
            voiced_prob=voiced_prob.astype(np.float32),
            frame_times_s=frame_times_s.astype(np.float32),
            hop_length=hop_length,
            sr_hz=sr_hz,
            estimator_name="pyin",
            estimator_version=version("librosa"),
            parameters={
                "fmin_hz": fmin_hz,
                "fmax_hz": fmax_hz,
                "hop_length": hop_length,
                "sr_hz": sr_hz,
            },
        )


register_estimator("pyin", PyinEstimator())
