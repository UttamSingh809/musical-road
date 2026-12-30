from __future__ import annotations

from pathlib import Path

import numpy as np
import soundfile as sf

from audio_musical_road.transcribe.pipeline import transcribe_audio


def _make_tone_wav(tmp_path: Path, *, clipped: bool = False) -> Path:
    sample_rate_hz = 44100
    time_s = np.linspace(
        0.0,
        1.0,
        sample_rate_hz,
        endpoint=False,
        dtype=np.float32,
    )
    amplitude = 1.5 if clipped else 0.5
    samples = amplitude * np.sin(2.0 * np.pi * 440.0 * time_s)
    if clipped:
        samples = np.clip(samples, -1.0, 1.0)
    path = tmp_path / "tone.wav"
    sf.write(path, samples.astype(np.float32), sample_rate_hz)
    return path


def test_transcribe_audio_returns_candidate_melody(tmp_path: Path) -> None:
    candidate = transcribe_audio(_make_tone_wav(tmp_path))

    assert candidate.melody.source == "transcribed"
    assert candidate.melody.events


def test_candidate_melody_events_have_transcribed_pitch_true(tmp_path: Path) -> None:
    candidate = transcribe_audio(_make_tone_wav(tmp_path))

    assert all(event.transcribed_pitch for event in candidate.melody.events)


def test_candidate_melody_has_preprocessing_log_with_estimator_version(
    tmp_path: Path,
) -> None:
    candidate = transcribe_audio(_make_tone_wav(tmp_path, clipped=True))

    assert candidate.melody.preprocessing_log[-1].details["estimator"] == "pyin"
    assert (
        candidate.melody.preprocessing_log[-1].details["estimator_version"]
        == candidate.track.estimator_version
    )
    assert any("input audio is clipped" in warning for warning in candidate.warnings)


def test_transcribe_audio_does_not_write_files(tmp_path: Path) -> None:
    audio_path = _make_tone_wav(tmp_path)

    transcribe_audio(audio_path)

    assert list(tmp_path.iterdir()) == [audio_path]
