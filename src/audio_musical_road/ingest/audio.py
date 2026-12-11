from __future__ import annotations

import hashlib
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol, cast

import librosa
import numpy as np
import soundfile as sf

from audio_musical_road.errors import MusicalRoadError, UnitMismatchError

CANONICAL_SAMPLE_RATE_HZ = 44100
CLIPPING_THRESHOLD = 1.0
SILENCE_DBFS_THRESHOLD = -60.0
SILENCE_MIN_DURATION_S = 0.1


class _AmplitudeToDb(Protocol):
    def __call__(self, samples: np.ndarray, *, ref: float) -> np.ndarray: ...


class _LibrosaLoad(Protocol):
    def __call__(
        self,
        path: str,
        *,
        sr: None,
        mono: bool,
        dtype: type[np.float32],
    ) -> tuple[np.ndarray, int]: ...


_librosa_load = cast(_LibrosaLoad, librosa.load)


def _require_sample_rate_hz(sample_rate_hz: int | float) -> int:
    if not math.isfinite(sample_rate_hz) or sample_rate_hz <= 0 or sample_rate_hz % 1 != 0:
        raise UnitMismatchError("sample_rate_hz", "positive integer", str(sample_rate_hz))
    return int(sample_rate_hz)


@dataclass(frozen=True)
class AudioInspection:
    """Inspection report for an audio file.

    Attributes:
        path: Path to the source audio file.
        duration_s: Duration in seconds.
        original_sample_rate_hz: Sample rate of the source file.
        original_channels: Number of channels in the source file.
        canonical_sample_rate_hz: Target sample rate (always 44100).
        clipped: True if any sample exceeds clipping threshold.
        silence_ranges_s: Tuple of (start_s, end_s) for detected silence.
        sha256: SHA256 hash of the source file bytes.
    """

    path: Path
    duration_s: float
    original_sample_rate_hz: int
    original_channels: int
    canonical_sample_rate_hz: int
    clipped: bool
    silence_ranges_s: tuple[tuple[float, float], ...]
    sha256: str


def _compute_sha256(path: Path) -> str:
    """Compute SHA256 hash of file bytes."""
    hasher = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def _detect_clipping(samples: np.ndarray) -> bool:
    """Detect if any sample exceeds clipping threshold."""
    return bool(np.any(np.abs(samples) >= CLIPPING_THRESHOLD))


def _detect_silence_ranges(samples: np.ndarray, sr: int) -> tuple[tuple[float, float], ...]:
    """Detect contiguous silence ranges using RMS energy.

    Args:
        samples: Audio samples (mono, float32, [-1, 1]).
        sr: Sample rate in Hz.

    Returns:
        Tuple of (start_s, end_s) for each silence region >= 0.1s.
    """
    # Use frame-based RMS for silence detection
    frame_length = int(sr * 0.02)  # 20ms frames
    hop_length = int(sr * 0.01)  # 10ms hop

    rms = librosa.feature.rms(
        y=samples,
        frame_length=frame_length,
        hop_length=hop_length,
    )[0]

    # Convert to dBFS
    amplitude_to_db = cast(_AmplitudeToDb, librosa.amplitude_to_db)
    rms_db: np.ndarray = amplitude_to_db(rms, ref=1.0)

    # Find silence frames
    is_silent: np.ndarray = rms_db < SILENCE_DBFS_THRESHOLD

    # Convert frame indices to time
    frame_times = librosa.frames_to_time(
        np.arange(len(is_silent)),
        sr=sr,
        hop_length=hop_length,
    )

    # Find contiguous silence regions
    silence_ranges: list[tuple[float, float]] = []
    in_silence = False
    silence_start = 0.0

    for i, silent in enumerate(is_silent):
        if silent and not in_silence:
            in_silence = True
            silence_start = frame_times[i]
        elif not silent and in_silence:
            in_silence = False
            silence_end = frame_times[i]
            if silence_end - silence_start >= SILENCE_MIN_DURATION_S:
                silence_ranges.append((silence_start, silence_end))

    # Handle silence at end of file
    if in_silence:
        silence_end = frame_times[-1] + hop_length / sr
        if silence_end - silence_start >= SILENCE_MIN_DURATION_S:
            silence_ranges.append((silence_start, silence_end))

    return tuple(silence_ranges)


def inspect_audio(path: Path) -> AudioInspection:
    """Inspect an audio file and return a deterministic report.

    Decodes with soundfile first; falls back to librosa.load for
    formats soundfile cannot decode (e.g., MP3).

    Args:
        path: Path to the audio file.

    Returns:
        AudioInspection with metadata and analysis.

    Raises:
        UnitMismatchError: If the file is empty or zero-length.
        MusicalRoadError: If the format is unsupported by both soundfile and librosa.
    """
    # Compute SHA256 of source bytes BEFORE decoding
    sha256 = _compute_sha256(path)

    # Try soundfile first
    try:
        info = sf.info(str(path))
        if info.frames == 0:
            raise UnitMismatchError("audio file", "non-zero frames", "zero frames")

        samples, sr = sf.read(str(path), dtype="float32", always_2d=True)
        # soundfile returns (frames, channels)
        original_channels = samples.shape[1]
        # Downmix to mono for analysis
        samples_mono = np.mean(samples, axis=1)
    except (sf.SoundFileError, RuntimeError):
        # Fallback to librosa
        try:
            samples_mono, sr = _librosa_load(str(path), sr=None, mono=True, dtype=np.float32)
            if len(samples_mono) == 0:
                raise UnitMismatchError("audio file", "non-zero frames", "zero frames")
            # Get original info from soundfile if possible
            try:
                info = sf.info(str(path))
                original_channels = info.channels
            except Exception:
                original_channels = 1
        except Exception as e:
            raise MusicalRoadError(
                f"Unsupported audio format: {path.suffix} — soundfile and librosa both failed: {e}"
            ) from e

    sr_hz = _require_sample_rate_hz(sr)
    duration_s = len(samples_mono) / sr_hz

    clipped = _detect_clipping(samples_mono)
    silence_ranges = _detect_silence_ranges(samples_mono, sr_hz)

    return AudioInspection(
        path=path,
        duration_s=duration_s,
        original_sample_rate_hz=sr_hz,
        original_channels=original_channels,
        canonical_sample_rate_hz=CANONICAL_SAMPLE_RATE_HZ,
        clipped=clipped,
        silence_ranges_s=silence_ranges,
        sha256=sha256,
    )


def load_audio(
    path: Path,
    target_sample_rate_hz: int = CANONICAL_SAMPLE_RATE_HZ,
    mono: bool = True,
) -> tuple[np.ndarray, int]:
    """Load and resample audio to target sample rate.

    Args:
        path: Path to the audio file.
        target_sample_rate_hz: Target sample rate (default 44100).
        mono: If True, downmix to mono.

    Returns:
        Tuple of (float32 samples, sample_rate). Samples are NOT
        normalized; amplitude is preserved for clipping detection.

    Raises:
        UnitMismatchError: If target_sample_rate_hz <= 0.
        MusicalRoadError: If the format is unsupported.
    """
    if target_sample_rate_hz <= 0:
        raise UnitMismatchError(
            "target_sample_rate_hz", "positive integer", str(target_sample_rate_hz)
        )

    # Try soundfile first
    try:
        samples, sr = sf.read(str(path), dtype="float32", always_2d=True)
        # samples shape: (frames, channels)
    except (sf.SoundFileError, RuntimeError):
        # Fallback to librosa
        try:
            samples, sr = _librosa_load(str(path), sr=None, mono=False, dtype=np.float32)
            if samples.ndim == 1:
                samples = samples[:, np.newaxis]
        except Exception as e:
            raise MusicalRoadError(
                f"Unsupported audio format: {path.suffix} — soundfile and librosa both failed: {e}"
            ) from e

    sr_hz = _require_sample_rate_hz(sr)

    # Downmix to mono if requested
    if mono and samples.shape[1] > 1:
        samples = np.mean(samples, axis=1)
    elif mono:
        samples = samples[:, 0]
    else:
        # Keep multi-channel, but we need to resample each channel
        pass

    # Resample if needed
    if sr_hz != target_sample_rate_hz:
        if mono:
            samples = librosa.resample(
                samples, orig_sr=sr_hz, target_sr=target_sample_rate_hz, res_type="soxr_vhq"
            )
        else:
            # Resample each channel
            resampled_channels: list[np.ndarray] = []
            for ch in range(samples.shape[1]):
                resampled: np.ndarray = librosa.resample(
                    samples[:, ch],
                    orig_sr=sr_hz,
                    target_sr=target_sample_rate_hz,
                    res_type="soxr_vhq",
                )
                resampled_channels.append(resampled)
            samples = np.column_stack(resampled_channels)

    return samples.astype(np.float32), target_sample_rate_hz
