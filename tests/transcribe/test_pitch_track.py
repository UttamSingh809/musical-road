from __future__ import annotations

import numpy as np
import pytest

from audio_musical_road.transcribe.estimators.base import PitchTrack


class TestPitchTrack:
    def test_pitch_track_validates_array_lengths(self) -> None:
        """Test that PitchTrack validates all arrays have same length."""
        f0_hz = np.array([440.0, 440.0], dtype=np.float32)
        voiced_flag = np.array([True, True], dtype=bool)
        voiced_prob = np.array([0.9, 0.9], dtype=np.float32)
        frame_times_s = np.array([0.0, 0.01], dtype=np.float32)

        # Valid - all same length
        track = PitchTrack(
            f0_hz=f0_hz,
            voiced_flag=voiced_flag,
            voiced_prob=voiced_prob,
            frame_times_s=frame_times_s,
            hop_length=512,
            sr_hz=44100,
            estimator_name="pyin",
            estimator_version="0.10.0",
            parameters={},
        )
        assert len(track.f0_hz) == 2

    def test_pitch_track_rejects_mismatched_lengths(self) -> None:
        """Test that PitchTrack rejects mismatched array lengths."""
        f0_hz = np.array([440.0, 440.0, 440.0], dtype=np.float32)  # 3 elements
        voiced_flag = np.array([True, True], dtype=bool)  # 2 elements
        voiced_prob = np.array([0.9, 0.9], dtype=np.float32)
        frame_times_s = np.array([0.0, 0.01], dtype=np.float32)

        with pytest.raises(ValueError, match="same length"):
            PitchTrack(
                f0_hz=f0_hz,
                voiced_flag=voiced_flag,
                voiced_prob=voiced_prob,
                frame_times_s=frame_times_s,
                hop_length=512,
                sr_hz=44100,
                estimator_name="pyin",
                estimator_version="0.10.0",
                parameters={},
            )

    def test_pitch_track_rejects_non_monotonic_times(self) -> None:
        """Test that PitchTrack rejects non-monotonic frame times."""
        f0_hz = np.array([440.0, 440.0], dtype=np.float32)
        voiced_flag = np.array([True, True], dtype=bool)
        voiced_prob = np.array([0.9, 0.9], dtype=np.float32)
        frame_times_s = np.array([0.01, 0.0], dtype=np.float32)  # Not increasing

        with pytest.raises(ValueError, match="strictly increasing"):
            PitchTrack(
                f0_hz=f0_hz,
                voiced_flag=voiced_flag,
                voiced_prob=voiced_prob,
                frame_times_s=frame_times_s,
                hop_length=512,
                sr_hz=44100,
                estimator_name="pyin",
                estimator_version="0.10.0",
                parameters={},
            )

    def test_pitch_track_rejects_invalid_voiced_prob(self) -> None:
        """Test that PitchTrack rejects voiced_prob outside [0, 1]."""
        f0_hz = np.array([440.0, 440.0], dtype=np.float32)
        voiced_flag = np.array([True, True], dtype=bool)
        voiced_prob = np.array([0.9, 1.5], dtype=np.float32)  # 1.5 > 1
        frame_times_s = np.array([0.0, 0.01], dtype=np.float32)

        with pytest.raises(ValueError, match="\[0, 1\]"):
            PitchTrack(
                f0_hz=f0_hz,
                voiced_flag=voiced_flag,
                voiced_prob=voiced_prob,
                frame_times_s=frame_times_s,
                hop_length=512,
                sr_hz=44100,
                estimator_name="pyin",
                estimator_version="0.10.0",
                parameters={},
            )

    def test_pitch_track_rejects_non_bool_voiced_flag(self) -> None:
        """Test that PitchTrack rejects non-boolean voiced_flag."""
        f0_hz = np.array([440.0, 440.0], dtype=np.float32)
        voiced_flag = np.array([1, 0], dtype=np.int32)  # Not bool
        voiced_prob = np.array([0.9, 0.9], dtype=np.float32)
        frame_times_s = np.array([0.0, 0.01], dtype=np.float32)

        with pytest.raises(ValueError, match="bool"):
            PitchTrack(
                f0_hz=f0_hz,
                voiced_flag=voiced_flag,
                voiced_prob=voiced_prob,
                frame_times_s=frame_times_s,
                hop_length=512,
                sr_hz=44100,
                estimator_name="pyin",
                estimator_version="0.10.0",
                parameters={},
            )
