from __future__ import annotations

from audio_musical_road.project.build import build_project
from audio_musical_road.project.confirmation import (
    ConfirmationRecord,
    melody_hash,
    read_confirmation_pair,
    require_confirmation,
    write_confirmation_pair,
)
from audio_musical_road.project.hashing import (
    canonical_json_bytes,
    sha256_of_file,
    sha256_of_json,
)
from audio_musical_road.project.reproduce import ReproduceResult, reproduce
from audio_musical_road.project.schema import (
    CalibrationRecord,
    ConstraintSummaryRecord,
    DesignParametersRecord,
    ManualSourceRecord,
    ProjectFile,
    SourceRecord,
    TranscribedSourceRecord,
    TransformationSummaryRecord,
    load_project,
    save_project,
)
from audio_musical_road.project.schemas import (
    AudioSource,
    TranscriptionSession,
)

"""Project management module for the musical road compiler.

This module provides project persistence with full provenance tracking.
"""

__all__ = [
    "AudioSource",
    "CalibrationRecord",
    "ConfirmationRecord",
    "ConstraintSummaryRecord",
    "DesignParametersRecord",
    "ManualSourceRecord",
    "ProjectFile",
    "ReproduceResult",
    "SourceRecord",
    "TranscribedSourceRecord",
    "TranscriptionSession",
    "TransformationSummaryRecord",
    "build_project",
    "canonical_json_bytes",
    "load_project",
    "melody_hash",
    "read_confirmation_pair",
    "reproduce",
    "require_confirmation",
    "save_project",
    "sha256_of_file",
    "sha256_of_json",
    "write_confirmation_pair",
]
