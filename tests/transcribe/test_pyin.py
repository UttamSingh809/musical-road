from __future__ import annotations

import tempfile
from pathlib import Path

import numpy as np
import pytest
import soundfile as sf

from audio_musical_road.ingest.audio import load_audio
from audio_musical_road.transcribe.estimators.pyin import PyinEstimator


class TestPyin:
    @pytest.fixture
    def tone_440_path(self) -> Path:
        """Create a 440 Hz tone fixture."""
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
            path = Path(f.name)
        sr = 44100
        duration = 2.0
        t = np.arange(int(sr * duration)) / sr
        samples = (0.9 * np.sin(2 * np.pi * 440 * t)).astype(np.float32)
        sf.write(str(path), samples, sr)
        yield path
        path.unlink()

    @pytest.fixture
    def silence_and_tone_path(self) -> Path:
        """Create a silence + tone fixture."""
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
            path = Path(f.name)
        sr = 44100
        silence = np.zeros(int(sr * 1.0), dtype=np.float32)
        t = np.arange(int(sr * 1.0)) / sr
        tone = (0.9 * np.sin(2 * np.pi * 440 * t)).astype(np.float32)
        samples = np.concatenate([silence, tone])
        sf.write(str(path), samples, sr)
        yield path
        path.unlink()

    @pytest.fixture
    def clipped_path(self) -> Path:
        """Create a clipped tone fixture."""
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
            path = Path(f.name)
        sr = 44100
        duration = 1.0
        t = np.arange(int(sr * duration)) / sr
        samples = np.clip(2.0 * np.sin(2 * np.pi * 440 * t), -1.0, 1.0).astype(np.float32)
        sf.write(str(path), samples, sr)
        yield path
        path.unlink()

    def test_pyin_estimates_440_within_5_cents(self, tone_440_path: Path) -> None:
        """Test that pYIN estimates 440 Hz within 5 cents."""
        samples, sr = load_audio(tone_440_path)
        estimator = PyinEstimator()
        track = estimator.estimate(samples, sr)

        # Get median F0 of voiced frames
        voiced_f0 = track.f0_hz[track.voiced_flag]
        median_f0 = np.nanmedian(voiced_f0)

        # 5 cents = 440 * 2^(5/1200) ≈ 441.27 Hz, 440 * 2^(-5/1200) ≈ 438.74 Hz
        assert median_f0 == pytest.approx(440.0, rel=5 / 1200)

    def test_pyin_marks_silence_as_unvoiced(self, silence_and_tone_path: Path) -> None:
        """Test that silence is marked as unvoiced."""
        samples, sr = load_audio(silence_and_tone_path)
        estimator = PyinEstimator()
        track = estimator.estimate(samples, sr)

        # First second should be mostly unvoiced
        # Frame rate = sr / hop_length = 44100 / 512 ≈ 86 frames/sec
        # First ~86 frames should be mostly unvoiced
        early_frames = track.voiced_flag[:100]
        # pYIN may produce some false positives in silence; allow tolerance
        assert np.sum(early_frames) < 20  # Mostly unvoiced in silence

    def test_pyin_does_not_crash_on_clipped_audio(self, clipped_path: Path) -> None:
        """Test that pYIN doesn't crash on clipped audio."""
        samples, sr = load_audio(clipped_path)
        estimator = PyinEstimator()
        track = estimator.estimate(samples, sr)

        # Should produce valid track
        assert len(track.f0_hz) > 0
        assert track.voiced_flag.dtype == np.bool_

    def test_pyin_estimator_version_is_recorded(self, tone_440_path: Path) -> None:
        """Test that estimator version is recorded in PitchTrack."""
        samples, sr = load_audio(tone_440_path)
        estimator = PyinEstimator()
        track = estimator.estimate(samples, sr)

        import librosa

        assert track.estimator_name == "pyin"
        assert track.estimator_version == librosa.__version__

    def test_pyin_parameters_recorded_in_track(self, tone_440_path: Path) -> None:
        """Test that estimator parameters are recorded in PitchTrack."""
        samples, sr = load_audio(tone_440_path)
        estimator = PyinEstimator()
        track = estimator.estimate(samples, sr, fmin_hz=80.0, fmax_hz=1000.0)

        assert track.parameters["fmin_hz"] == 80.0
        assert track.parameters["fmax_hz"] == 1000.0
        assert track.parameters["hop_length"] == 512
        assert track.parameters["sr_hz"] == sr
