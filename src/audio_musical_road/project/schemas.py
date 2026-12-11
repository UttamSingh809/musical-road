from __future__ import annotations

import hashlib
import json
import math
from datetime import UTC, datetime
from pathlib import Path
from typing import Protocol, cast
from uuid import uuid4

import librosa
import numpy as np
from pydantic import BaseModel, ConfigDict, Field

from audio_musical_road.errors import UnitMismatchError
from audio_musical_road.geometry.layout import Layout
from audio_musical_road.melody.schemas import Melody, MusicalEvent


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


def _utc_timestamp_now() -> str:
    return datetime.now(UTC).isoformat().replace("+00:00", "Z")


"""Project file schemas for persistence and provenance.

This module defines the complete JSON project file format that captures
all inputs, intermediate results, and outputs for full reproducibility.
"""


class AudioSource(BaseModel):
    """Metadata for an audio source file."""

    model_config = ConfigDict(extra="forbid")

    path: str
    sha256: str
    duration_s: float
    sample_rate_hz: int
    channels: int
    format: str
    file_size_bytes: int


class TranscriptionSession(BaseModel):
    """A single transcription attempt with all parameters and results."""

    model_config = ConfigDict(extra="forbid")

    id: str = Field(default_factory=lambda: f"ts_{uuid4().hex[:8]}")
    timestamp_utc: str = Field(default_factory=_utc_timestamp_now)
    estimator_name: str
    estimator_version: str
    parameters: dict[str, float | int | str]
    audio_source_id: str
    events: list[MusicalEvent]
    unvoiced_frame_count: int
    short_note_rejection_count: int
    notes: str = ""


class CSVExportResult(BaseModel):
    """Result of CSV export."""

    model_config = ConfigDict(extra="forbid")

    path: str
    sha256: str
    row_count: int


class ProjectFile(BaseModel):
    """Complete project file for full reproducibility.

    Contains all inputs, intermediate results, and outputs needed to
    reproduce the exact same outputs from the same inputs.
    """

    model_config = ConfigDict(extra="forbid")

    # Project metadata
    project_id: str = Field(default_factory=lambda: f"proj_{uuid4().hex[:8]}")
    created_utc: str = Field(default_factory=_utc_timestamp_now)
    modified_utc: str = Field(default_factory=_utc_timestamp_now)
    schema_version: int = 1
    title: str = ""
    description: str = ""

    # Audio sources
    audio_sources: dict[str, AudioSource] = Field(default_factory=dict)

    # Transcription sessions (can be multiple)
    transcription_sessions: dict[str, TranscriptionSession] = Field(default_factory=dict)

    # Current working melody (after human review/editing)
    melody: Melody | None = None

    # Geometry output
    geometry: Layout | None = None

    # Export outputs
    csv_export: CSVExportResult | None = None

    # Pipeline configuration
    target_speed_m_s: float | None = None
    groove_width_m: float | None = None
    calibration_factor: float = 1.0

    # Pipeline run metadata
    pipeline_version: str = "0.1.0"
    git_commit: str | None = None

    def add_audio_source(self, path: Path) -> str:
        """Add an audio source and return its ID."""
        if not path.exists():
            raise FileNotFoundError(f"Audio file not found: {path}")

        # Compute SHA256
        sha256 = hashlib.sha256(path.read_bytes()).hexdigest()

        # Get audio info via librosa
        y, sr = _librosa_load(str(path), sr=None, mono=False, dtype=np.float32)
        duration_s = librosa.get_duration(y=y, sr=sr)
        channels = 1 if y.ndim == 1 else y.shape[0]

        # Get format
        import soundfile as sf

        info = sf.info(str(path))
        fmt = info.format or path.suffix.lstrip(".")
        file_size = path.stat().st_size

        audio_id = f"aud_{uuid4().hex[:8]}"
        if not math.isfinite(sr) or sr <= 0 or int(sr) != sr:
            raise UnitMismatchError("sample_rate_hz", "positive integer", str(sr))
        sample_rate_hz = int(sr)
        source = AudioSource(
            path=str(path.absolute()),
            sha256=sha256,
            duration_s=duration_s,
            sample_rate_hz=sample_rate_hz,
            channels=channels,
            format=fmt,
            file_size_bytes=file_size,
        )
        self.audio_sources[audio_id] = source
        return audio_id

    def add_transcription_session(
        self,
        audio_source_id: str,
        estimator_name: str,
        estimator_version: str,
        parameters: dict[str, float | int | str],
        events: list[MusicalEvent],
        unvoiced_frame_count: int,
        short_note_rejection_count: int,
        notes: str = "",
    ) -> TranscriptionSession:
        """Add a transcription session."""
        if audio_source_id not in self.audio_sources:
            raise ValueError(f"Unknown audio_source_id: {audio_source_id}")

        session = TranscriptionSession(
            estimator_name=estimator_name,
            estimator_version=estimator_version,
            parameters=parameters,
            audio_source_id=audio_source_id,
            events=events,
            unvoiced_frame_count=unvoiced_frame_count,
            short_note_rejection_count=short_note_rejection_count,
            notes=notes,
        )
        self.transcription_sessions[session.id] = session
        return session

    def set_melody(self, melody: Melody) -> None:
        """Set the working melody (after human review)."""
        self.melody = melody
        self.modified_utc = _utc_timestamp_now()

    def set_geometry(self, geometry: Layout) -> None:
        """Set the geometry output."""
        self.geometry = geometry
        self.modified_utc = _utc_timestamp_now()

    def set_csv_export(self, result: CSVExportResult) -> None:
        """Set the CSV export result."""
        self.csv_export = result
        self.modified_utc = _utc_timestamp_now()

    def to_json(self, path: Path, indent: int = 2) -> None:
        """Write project file to JSON."""
        # Convert to dict with proper serialization
        data = self.model_dump(mode="json")
        path.write_text(json.dumps(data, indent=indent))

    @classmethod
    def from_json(cls, path: Path) -> ProjectFile:
        """Load project file from JSON."""
        data = json.loads(path.read_text())
        return cls.model_validate(data)

    def verify_audio_hashes(self) -> dict[str, bool]:
        """Verify SHA256 of all audio sources against current files.

        Returns dict of audio_id -> match (True/False).
        """
        results: dict[str, bool] = {}
        for audio_id, source in self.audio_sources.items():
            try:
                current_sha = hashlib.sha256(Path(source.path).read_bytes()).hexdigest()
                results[audio_id] = current_sha == source.sha256
            except Exception:
                results[audio_id] = False
        return results


def load_project(path: Path) -> ProjectFile:
    """Load a project file."""
    return ProjectFile.from_json(path)


def save_project(project: ProjectFile, path: Path, indent: int = 2) -> None:
    """Save a project file."""
    project.to_json(path, indent)
