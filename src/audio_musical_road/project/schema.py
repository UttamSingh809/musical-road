from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from audio_musical_road.safety import get_safety_banner

"""Project file Pydantic schema with full provenance chain.

This module defines the ProjectFile v1.0 schema that records the complete
provenance chain from source artifact to geometry hash.
"""

# Hash pattern: 64 lowercase hex characters
HASH_PATTERN = r"^[0-9a-f]{64}$"


class ManualSourceRecord(BaseModel):
    """Record for a manually entered melody source."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    kind: Literal["manual"]
    source_path: str
    source_hash: str = Field(pattern=HASH_PATTERN)
    melody_hash: str = Field(pattern=HASH_PATTERN)


class TranscribedSourceRecord(BaseModel):
    """Record for a transcribed audio source."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    kind: Literal["transcribed"]
    source_path: str
    source_hash: str = Field(pattern=HASH_PATTERN)
    candidate_path: str | None = None
    candidate_hash: str = Field(pattern=HASH_PATTERN)
    melody_hash: str = Field(pattern=HASH_PATTERN)
    confirmation_path: str
    confirmation_hash: str = Field(pattern=HASH_PATTERN)
    estimator_name: str
    estimator_version: str
    estimator_parameters: dict[str, float | int | str]
    librosa_version: str
    numpy_version: str
    soundfile_version: str


SourceRecord = ManualSourceRecord | TranscribedSourceRecord


class DesignParametersRecord(BaseModel):
    """Design parameters used for the layout compilation."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    target_speed_m_s: float
    groove_width_m: float
    groove_depth_m: float
    road_length_budget_m: float | None
    min_repetition_distance_m: float
    speed_min_m_s: float
    speed_max_m_s: float
    depth_min_m: float
    depth_max_m: float
    width_min_m: float
    min_note_duration_s: float
    tight_tolerance_margin_m: float
    large_interval_semitones: int
    preserve_rests: bool = False


class CalibrationRecord(BaseModel):
    """Calibration parameters."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    factor: float
    source: str
    notes: str | None = None


class ConstraintSummaryRecord(BaseModel):
    """Summary of constraint checking results."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    hard_failures: int
    warnings: tuple[str, ...]
    checker_version: str = "1.0"


class TransformationSummaryRecord(BaseModel):
    """Summary of transformations applied during optimization."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    applied: bool
    entry_count: int
    entries_hash: str = Field(pattern=HASH_PATTERN)


class ProjectFile(BaseModel):
    """Complete project file for full reproducibility.

    Contains all inputs, intermediate results, and outputs needed to
    reproduce the exact same outputs from the same inputs.

    The self-hash (project_hash) is computed as follows:
    1. Create dict with project_hash="" and created_utc set
    2. Compute sha256 of canonical JSON (excluding created_utc from hash)
    3. Assign computed hash to project_hash
    4. Return new ProjectFile via model_copy

    This means the self-hash is a hash of the SEMANTIC CONTENT only,
    not the wall-clock metadata. Reproduce works across machines and
    time zones because created_utc is excluded from the hashed payload.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    schema_version: Literal["1.0"]
    created_utc: datetime
    software_version: str
    project_hash: str = Field(pattern=HASH_PATTERN)
    source: SourceRecord
    design_parameters: DesignParametersRecord
    calibration: CalibrationRecord
    constraints: ConstraintSummaryRecord
    transformations: TransformationSummaryRecord
    geometry_path: str
    geometry_hash: str = Field(pattern=HASH_PATTERN)
    safety_notice: str

    @model_validator(mode="after")
    def validate_safety_notice(self) -> ProjectFile:
        """Ensure safety_notice matches the canonical banner."""
        if self.safety_notice != get_safety_banner():
            raise ValueError("safety_notice must exactly match safety.get_safety_banner()")
        return self

    @model_validator(mode="after")
    def validate_transcribed_fields(self) -> ProjectFile:
        """Ensure transcribed sources have confirmation fields."""
        if self.source.kind == "transcribed":
            # TranscribedSourceRecord has these fields as required
            # This validator ensures they are present (pydantic already enforces)
            pass
        return self

    @model_validator(mode="after")
    def validate_hard_failures_zero(self) -> ProjectFile:
        """Ensure no hard failures in a valid project."""
        if self.constraints.hard_failures != 0:
            raise ValueError("constraints.hard_failures must be 0 for a valid project")
        return self


def save_project(project: ProjectFile, path: Path, indent: int = 2) -> None:
    """Save a ProjectFile to JSON."""
    data = project.model_dump(mode="json")
    if "preserve_rests" not in project.design_parameters.model_fields_set:
        data["design_parameters"].pop("preserve_rests", None)
    path.write_text(json.dumps(data, indent=indent), encoding="utf-8")


def load_project(path: Path) -> ProjectFile:
    """Load a ProjectFile from JSON."""
    data = json.loads(path.read_text(encoding="utf-8"))
    return ProjectFile.model_validate(data)
