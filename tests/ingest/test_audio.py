from __future__ import annotations

import tempfile
from pathlib import Path

import numpy as np
import pytest
import soundfile as sf

from audio_musical_road.errors import UnitMismatchError
from audio_musical_road.ingest.audio import inspect_audio, load_audio


class TestInspectAudio:
    def test_inspect_tone_440_returns_expected_duration(self) -> None:
        """Test that a 440 Hz tone has expected duration."""
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
            path = Path(f.name)
        try:
            # Generate 2.0s 440 Hz tone at 44100 Hz, amplitude 0.9 to avoid clipping
            sr = 44100
            duration = 2.0
            t = np.arange(int(sr * duration)) / sr
            samples = (0.9 * np.sin(2 * np.pi * 440 * t)).astype(np.float32)
            sf.write(str(path), samples, sr)

            inspection = inspect_audio(path)

            assert inspection.duration_s == pytest.approx(duration, abs=0.01)
            assert inspection.original_sample_rate_hz == sr
            assert inspection.original_channels == 1
            assert inspection.canonical_sample_rate_hz == 44100
            assert not inspection.clipped
        finally:
            path.unlink()

    def test_inspect_detects_stereo(self) -> None:
        """Test that stereo audio is detected."""
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
            path = Path(f.name)
        try:
            sr = 44100
            duration = 1.0
            t = np.arange(int(sr * duration)) / sr
            left = np.sin(2 * np.pi * 440 * t).astype(np.float32)
            right = np.sin(2 * np.pi * 880 * t).astype(np.float32)
            samples = np.column_stack([left, right])
            sf.write(str(path), samples, sr)

            inspection = inspect_audio(path)

            assert inspection.original_channels == 2
        finally:
            path.unlink()

    def test_inspect_detects_clipping(self) -> None:
        """Test that clipping is detected."""
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
            path = Path(f.name)
        try:
            sr = 44100
            duration = 1.0
            t = np.arange(int(sr * duration)) / sr
            # Create a clipped signal (amplitude > 1.0)
            samples = np.clip(2.0 * np.sin(2 * np.pi * 440 * t), -1.0, 1.0).astype(np.float32)
            sf.write(str(path), samples, sr)

            inspection = inspect_audio(path)

            assert inspection.clipped
        finally:
            path.unlink()

    def test_inspect_detects_silence_ranges(self) -> None:
        """Test that silence ranges are detected."""
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
            path = Path(f.name)
        try:
            sr = 44100
            # 0.5s silence, 0.5s tone, 0.5s silence
            silence = np.zeros(int(sr * 0.5), dtype=np.float32)
            t = np.arange(int(sr * 0.5)) / sr
            tone = np.sin(2 * np.pi * 440 * t).astype(np.float32)
            samples = np.concatenate([silence, tone, silence])
            sf.write(str(path), samples, sr)

            inspection = inspect_audio(path)

            assert len(inspection.silence_ranges_s) >= 2
            # First silence: 0.0 to ~0.5
            # Second silence: ~1.0 to ~1.5
            assert inspection.silence_ranges_s[0][0] == pytest.approx(0.0, abs=0.05)
            assert inspection.silence_ranges_s[0][1] == pytest.approx(0.5, abs=0.05)
        finally:
            path.unlink()

    def test_inspect_sha256_is_stable(self) -> None:
        """Test that SHA256 is stable for same file."""
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
            path = Path(f.name)
        try:
            sr = 44100
            duration = 1.0
            t = np.arange(int(sr * duration)) / sr
            samples = np.sin(2 * np.pi * 440 * t).astype(np.float32)
            sf.write(str(path), samples, sr)

            inspection1 = inspect_audio(path)
            inspection2 = inspect_audio(path)

            assert inspection1.sha256 == inspection2.sha256
            assert len(inspection1.sha256) == 64  # SHA256 hex length
        finally:
            path.unlink()

    def test_inspect_raises_on_empty_file(self) -> None:
        """Test that empty file raises UnitMismatchError."""
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
            path = Path(f.name)
        try:
            # Write an empty WAV file (just header)
            sf.write(str(path), np.array([], dtype=np.float32), 44100)

            with pytest.raises(UnitMismatchError):
                inspect_audio(path)
        finally:
            path.unlink()

    def test_inspect_raises_on_unsupported_format(self) -> None:
        """Test that unsupported format raises MusicalRoadError."""
        from audio_musical_road.errors import MusicalRoadError

        with tempfile.NamedTemporaryFile(suffix=".xyz", delete=False) as f:
            path = Path(f.name)
        try:
            path.write_bytes(b"not audio data")

            with pytest.raises(MusicalRoadError, match="format"):
                inspect_audio(path)
        finally:
            path.unlink()


class TestLoadAudio:
    def test_load_audio_resamples_to_canonical_rate(self) -> None:
        """Test that audio is resampled to 44100 Hz."""
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
            path = Path(f.name)
        try:
            sr = 22050  # Half of canonical
            duration = 1.0
            t = np.arange(int(sr * duration)) / sr
            samples = np.sin(2 * np.pi * 440 * t).astype(np.float32)
            sf.write(str(path), samples, sr)

            loaded_samples, loaded_sr = load_audio(path)

            assert loaded_sr == 44100
            assert len(loaded_samples) == pytest.approx(44100 * duration, abs=10)
        finally:
            path.unlink()

    def test_load_audio_downmixes_stereo_to_mono(self) -> None:
        """Test that stereo audio is downmixed to mono."""
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
            path = Path(f.name)
        try:
            sr = 44100
            duration = 1.0
            t = np.arange(int(sr * duration)) / sr
            left = np.sin(2 * np.pi * 440 * t).astype(np.float32)
            right = np.sin(2 * np.pi * 880 * t).astype(np.float32)
            samples = np.column_stack([left, right])
            sf.write(str(path), samples, sr)

            loaded_samples, loaded_sr = load_audio(path)

            assert loaded_sr == 44100
            assert loaded_samples.ndim == 1
            # Should be average of both channels (allow small numerical differences from resampling)
            expected = (left + right) / 2
            np.testing.assert_allclose(loaded_samples, expected, rtol=1e-3, atol=1e-4)
        finally:
            path.unlink()

    def test_load_audio_preserves_amplitude_for_clipping(self) -> None:
        """Test that clipping is preserved (no silent normalization)."""
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
            path = Path(f.name)
        try:
            sr = 44100
            duration = 1.0
            t = np.arange(int(sr * duration)) / sr
            # Create a clipped signal at 0.9 amplitude
            samples = np.clip(0.9 * np.sin(2 * np.pi * 440 * t), -0.9, 0.9).astype(np.float32)
            sf.write(str(path), samples, sr)

            loaded_samples, _ = load_audio(path)

            # Max amplitude should be ~0.9 (clipped), not normalized to 1.0
            max_amp = np.max(np.abs(loaded_samples))
            assert max_amp == pytest.approx(0.9, abs=0.02)
            assert max_amp < 1.0
        finally:
            path.unlink()

    def test_load_audio_rejects_non_positive_sample_rate(self) -> None:
        """Test that non-positive target sample rate raises UnitMismatchError."""
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
            path = Path(f.name)
        try:
            sr = 44100
            duration = 1.0
            t = np.arange(int(sr * duration)) / sr
            samples = np.sin(2 * np.pi * 440 * t).astype(np.float32)
            sf.write(str(path), samples, sr)

            with pytest.raises(UnitMismatchError):
                load_audio(path, target_sample_rate_hz=0)
            with pytest.raises(UnitMismatchError):
                load_audio(path, target_sample_rate_hz=-100)
        finally:
            path.unlink()
