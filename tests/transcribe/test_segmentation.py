from __future__ import annotations

import tempfile
from pathlib import Path

import numpy as np
import pytest
import soundfile as sf

from audio_musical_road.ingest.audio import load_audio
from audio_musical_road.transcribe.estimators.pyin import PyinEstimator
from audio_musical_road.transcribe.segmentation import frames_to_events


class TestSegmentation:
    @pytest.fixture
    def pure_tone_path(self) -> Path:
        """Create a pure 440 Hz tone fixture."""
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
    def vibrato_path(self) -> Path:
        """Create a vibrato tone fixture (440 Hz ±20 cents at 5 Hz)."""
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
            path = Path(f.name)
        sr = 44100
        duration = 2.0
        t = np.arange(int(sr * duration)) / sr
        # Vibrato: frequency modulation
        vibrato_rate = 5.0  # Hz
        vibrato_depth_cents = 20.0  # cents
        vibrato_depth_ratio = 2 ** (vibrato_depth_cents / 1200)
        freq_mod = 440 * (1 + (vibrato_depth_ratio - 1) * np.sin(2 * np.pi * vibrato_rate * t))
        phase = 2 * np.pi * np.cumsum(freq_mod) / sr
        samples = (0.9 * np.sin(phase)).astype(np.float32)
        sf.write(str(path), samples, sr)
        yield path
        path.unlink()

    def test_pure_tone_produces_one_event(self, pure_tone_path: Path) -> None:
        """Test that a pure tone produces a single event."""
        samples, sr = load_audio(pure_tone_path)
        estimator = PyinEstimator()
        track = estimator.estimate(samples, sr)

        events, _unvoiced_count, short_count = frames_to_events(track)

        assert len(events) == 1
        assert events[0].pitch_hz == pytest.approx(440.0, rel=0.01)
        assert events[0].midi_note is None
        assert events[0].source == "transcribed"
        assert events[0].voicing_flag is True
        assert events[0].edited_by_user is False
        assert events[0].transcribed_pitch is True
        assert short_count == 0

    def test_silence_and_tone_produces_one_event(self, silence_and_tone_path: Path) -> None:
        """Test that silence + tone produces one event (silence doesn't create event)."""
        samples, sr = load_audio(silence_and_tone_path)
        estimator = PyinEstimator()
        track = estimator.estimate(samples, sr)

        events, unvoiced_count, short_count = frames_to_events(track)

        assert len(events) == 1
        assert events[0].pitch_hz == pytest.approx(440.0, rel=0.01)
        assert unvoiced_count > 0  # Silence frames counted
        assert short_count == 0

    def test_unvoiced_frame_count_is_returned(self, silence_and_tone_path: Path) -> None:
        """Test that unvoiced frame count is returned."""
        samples, sr = load_audio(silence_and_tone_path)
        estimator = PyinEstimator()
        track = estimator.estimate(samples, sr)

        _events, unvoiced_count, _short_count = frames_to_events(track)

        assert unvoiced_count > 0
        # Silence duration is 1.0s, hop=512, frame rate ≈ 86 Hz
        # So ~86 unvoiced frames expected
        assert unvoiced_count == pytest.approx(86, abs=20)

    def test_short_note_below_min_is_dropped_and_counted(self) -> None:
        """Test that notes shorter than min_note_duration_s are dropped and counted."""
        # Create a track with a very short voiced run
        f0_hz = np.array([440.0] * 5 + [np.nan] * 10, dtype=np.float32)  # ~5 frames voiced
        voiced_flag = np.array([True] * 5 + [False] * 10, dtype=bool)
        voiced_prob = np.array([0.9] * 5 + [0.1] * 10, dtype=np.float32)
        frame_times_s = np.arange(15) * 512 / 44100

        from audio_musical_road.transcribe.estimators.base import PitchTrack

        track = PitchTrack(
            f0_hz=f0_hz,
            voiced_flag=voiced_flag,
            voiced_prob=voiced_prob,
            frame_times_s=frame_times_s,
            hop_length=512,
            sr_hz=44100,
            estimator_name="test",
            estimator_version="0.1.0",
            parameters={},
        )

        events, _unvoiced_count, short_count = frames_to_events(track, min_note_duration_s=0.1)

        # 5 frames at 512/44100 ≈ 0.058s < 0.1s min duration
        assert len(events) == 0
        assert short_count == 1

    def test_pitch_jump_above_semitone_threshold_splits_run(self) -> None:
        """Test that a pitch jump above threshold splits the run."""
        # Two distinct pitches separated by unvoiced frames
        f0_hz = np.array([440.0] * 20 + [np.nan] * 5 + [880.0] * 20, dtype=np.float32)
        voiced_flag = np.array([True] * 20 + [False] * 5 + [True] * 20, dtype=bool)
        voiced_prob = np.array([0.9] * 20 + [0.1] * 5 + [0.9] * 20, dtype=np.float32)
        frame_times_s = np.arange(45) * 512 / 44100

        from audio_musical_road.transcribe.estimators.base import PitchTrack

        track = PitchTrack(
            f0_hz=f0_hz,
            voiced_flag=voiced_flag,
            voiced_prob=voiced_prob,
            frame_times_s=frame_times_s,
            hop_length=512,
            sr_hz=44100,
            estimator_name="test",
            estimator_version="0.1.0",
            parameters={},
        )

        events, _unvoiced_count, short_count = frames_to_events(track)

        assert len(events) == 2
        assert events[0].pitch_hz == pytest.approx(440.0, rel=0.02)
        assert events[1].pitch_hz == pytest.approx(880.0, rel=0.02)
        assert short_count == 0

    def test_event_pitch_is_median_of_run_not_last_frame(self) -> None:
        """Test that event pitch is median of run, not last frame."""
        # Create a run with frequency sweep
        f0_vals = np.linspace(440, 460, 20)
        f0_hz = np.array(f0_vals, dtype=np.float32)
        voiced_flag = np.array([True] * 20, dtype=bool)
        voiced_prob = np.array([0.9] * 20, dtype=np.float32)
        frame_times_s = np.arange(20) * 512 / 44100

        from audio_musical_road.transcribe.estimators.base import PitchTrack

        track = PitchTrack(
            f0_hz=f0_hz,
            voiced_flag=voiced_flag,
            voiced_prob=voiced_prob,
            frame_times_s=frame_times_s,
            hop_length=512,
            sr_hz=44100,
            estimator_name="test",
            estimator_version="0.1.0",
            parameters={},
        )

        events, _, _ = frames_to_events(track)

        assert len(events) == 1
        # Median should be ~450 Hz (middle of sweep)
        assert events[0].pitch_hz == pytest.approx(450.0, abs=2.0)
        assert events[0].midi_note is None

    def test_transcribed_events_have_transcribed_pitch_true(self, pure_tone_path: Path) -> None:
        """Test that transcribed events have transcribed_pitch=True."""
        samples, sr = load_audio(pure_tone_path)
        estimator = PyinEstimator()
        track = estimator.estimate(samples, sr)

        events, _, _ = frames_to_events(track)

        assert events[0].transcribed_pitch is True

    def test_transcribed_events_have_edited_by_user_false(self, pure_tone_path: Path) -> None:
        """Test that transcribed events have edited_by_user=False."""
        samples, sr = load_audio(pure_tone_path)
        estimator = PyinEstimator()
        track = estimator.estimate(samples, sr)

        events, _, _ = frames_to_events(track)

        assert events[0].edited_by_user is False

    def test_transcribed_events_have_confidence_from_voiced_prob(
        self, pure_tone_path: Path
    ) -> None:
        """Test that event confidence comes from mean voiced_prob."""
        samples, sr = load_audio(pure_tone_path)
        estimator = PyinEstimator()
        track = estimator.estimate(samples, sr)

        events, _, _ = frames_to_events(track)

        assert events[0].confidence > 0.5  # High confidence for pure tone
        assert events[0].confidence <= 1.0

    def test_vibrato_does_not_split_into_many_events(self, vibrato_path: Path) -> None:
        """Test that vibrato doesn't split into many events."""
        samples, sr = load_audio(vibrato_path)
        estimator = PyinEstimator()
        track = estimator.estimate(samples, sr)

        events, _, _ = frames_to_events(track)

        # 20-cent vibrato should produce <= 2 events
        assert len(events) <= 2
