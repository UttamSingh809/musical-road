from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

from audio_musical_road.constraints import CheckerReport, DesignParameters
from audio_musical_road.constraints.log import TransformationLog
from audio_musical_road.geometry.layout import Layout
from audio_musical_road.melody.schemas import Melody
from audio_musical_road.physics.calibration import CalibrationParameters
from audio_musical_road.project.hashing import (
    canonical_json_bytes,
    sha256_of_bytes,
    sha256_of_file,
    sha256_of_json,
)
from audio_musical_road.project.schema import (
    CalibrationRecord,
    ConstraintSummaryRecord,
    DesignParametersRecord,
    ManualSourceRecord,
    ProjectFile,
    TranscribedSourceRecord,
    TransformationSummaryRecord,
)
from audio_musical_road.safety import get_safety_banner
from audio_musical_road.transcribe.estimators.base import PitchTrack

"""Build a ProjectFile from pipeline state.

This module assembles the provenance-complete ProjectFile from all
pipeline outputs. It computes every hash using the canonical hashing
functions from hashing.py.
"""


def _compute_entries_hash(transformation_log: TransformationLog | None) -> str:
    """Compute hash of the transformation log entries."""
    if transformation_log is None or not transformation_log.entries:
        # Hash of empty canonical JSON array
        return sha256_of_json([])
    entries_data = [entry.to_dict() for entry in transformation_log.entries]
    return sha256_of_json(entries_data)


def _melody_to_json_bytes(melody: Melody) -> bytes:
    """Convert melody to canonical JSON bytes for hashing."""
    # Use model_dump with mode='json' to get JSON-serializable dict
    data = melody.model_dump(mode="json")
    # Ensure deterministic key order at top level
    ordered_data = {
        "schema_version": data["schema_version"],
        "melody_id": data["melody_id"],
        "source": data["source"],
        "events": data["events"],
        "preprocessing_log": data["preprocessing_log"],
    }
    return canonical_json_bytes(ordered_data)


def _compute_melody_hash(melody: Melody) -> str:
    """Compute hash of a melody."""
    return sha256_of_bytes(_melody_to_json_bytes(melody))


def build_project(
    source_path: Path,
    melody: Melody,
    confirmation: Melody | None,
    design_parameters: DesignParameters,
    calibration: CalibrationParameters,
    layout: Layout,
    checker_report: CheckerReport,
    transformation_log: TransformationLog | None,
    geometry_path: Path,
    estimator_track: PitchTrack | None,
    output_dir: Path,
    preserve_rests: bool = False,
) -> ProjectFile:
    """Assemble a ProjectFile from all pipeline state.

    Args:
        source_path: Path to the source file (audio or melody CSV/JSON).
        melody: The confirmed or manual melody.
        confirmation: The ConfirmedMelody if source was transcribed, else None.
        design_parameters: Design parameters used.
        calibration: Calibration parameters used.
        layout: The compiled layout.
        checker_report: Constraint checker report.
        transformation_log: Transformation log from optimizer (may be None).
        geometry_path: Path to the chainage.csv file.
        estimator_track: PitchTrack from transcription (None for manual).
        output_dir: Output directory (all paths in ProjectFile are relative to this).
        preserve_rests: Whether inter-note rests were preserved in the layout.

    Returns:
        A complete ProjectFile with all hashes computed.

    Raises:
        MusicalRoadError: If validation fails.
    """
    from audio_musical_road.errors import MusicalRoadError

    # Validate transcribed source requirements
    if melody.source == "transcribed" and confirmation is None:
        raise MusicalRoadError(
            "transcribed source requires a confirmation melody",
            "build_project",
            "provide a confirmed melody",
        )
    # Validate hard failures
    if not checker_report.passed:
        raise MusicalRoadError(
            "cannot build project with hard constraint failures",
            "build_project",
            "fix hard failures before building project",
        )

    # Compute source hash
    source_hash = sha256_of_file(source_path)

    # Compute melody hash
    melody_hash = _compute_melody_hash(melody)

    # Make paths relative to output_dir
    def make_relative(p: Path) -> str:
        try:
            return str(p.relative_to(output_dir))
        except ValueError:
            # Path is not relative to output_dir; use as-is
            return str(p)

    source_rel = make_relative(source_path)
    geometry_rel = make_relative(geometry_path)

    # Build source record
    if melody.source == "transcribed":
        if estimator_track is None:
            raise MusicalRoadError(
                "transcribed source requires an estimator track",
                "build_project",
                "provide the PitchTrack from transcription",
            )
        # For transcribed, we need the candidate and confirmation
        if confirmation is None:
            raise MusicalRoadError(
                "confirmation is required for transcribed source",
                "build_project",
                "provide confirmed melody",
            )
        candidate_hash = _compute_melody_hash(confirmation)  # candidate is the transcribed melody
        confirmation_hash = _compute_melody_hash(melody)  # melody is the confirmed one

        # Candidate and confirmation paths (relative to output_dir)
        # These would typically be in the output_dir
        candidate_path = make_relative(output_dir / "candidate_melody.json")
        confirmation_path = make_relative(output_dir / "confirmed_melody.json")

        source_record = TranscribedSourceRecord(
            kind="transcribed",
            source_path=source_rel,
            source_hash=source_hash,
            candidate_path=candidate_path,
            candidate_hash=candidate_hash,
            melody_hash=melody_hash,
            confirmation_path=confirmation_path,
            confirmation_hash=confirmation_hash,
            estimator_name=estimator_track.estimator_name,
            estimator_version=estimator_track.estimator_version,
            estimator_parameters=estimator_track.parameters,
            librosa_version="unknown",  # TODO: get actual version
            numpy_version="unknown",
            soundfile_version="unknown",
        )
    else:
        source_record = ManualSourceRecord(
            kind="manual",
            source_path=source_rel,
            source_hash=source_hash,
            melody_hash=melody_hash,
        )

    # Build design parameters record
    design_record_data: dict[str, object] = {
        "target_speed_m_s": design_parameters.target_speed_m_s,
        "groove_width_m": design_parameters.groove_width_m,
        "groove_depth_m": design_parameters.groove_depth_m,
        "road_length_budget_m": design_parameters.road_length_budget_m,
        "min_repetition_distance_m": design_parameters.min_repetition_distance_m,
        "speed_min_m_s": design_parameters.speed_min_m_s,
        "speed_max_m_s": design_parameters.speed_max_m_s,
        "depth_min_m": design_parameters.depth_min_m,
        "depth_max_m": design_parameters.depth_max_m,
        "width_min_m": design_parameters.width_min_m,
        "min_note_duration_s": design_parameters.min_note_duration_s,
        "tight_tolerance_margin_m": design_parameters.tight_tolerance_margin_m,
        "large_interval_semitones": design_parameters.large_interval_semitones,
    }

    if preserve_rests:
        design_record_data["preserve_rests"] = True
    design_record = DesignParametersRecord.model_validate(design_record_data)

    # Build calibration record
    calibration_record = CalibrationRecord(
        factor=calibration.factor,
        source=calibration.source,
        notes=calibration.notes,
    )

    # Build constraints summary
    hard_failures = list(checker_report.hard_failures)
    warnings_list = [w.message for w in checker_report.warnings]
    constraints_record = ConstraintSummaryRecord(
        hard_failures=len(hard_failures),
        warnings=tuple(warnings_list),
        checker_version="1.0",
    )

    # Build transformations summary
    entries_hash = _compute_entries_hash(transformation_log)
    applied = transformation_log is not None and len(transformation_log.entries) > 0
    entry_count = len(transformation_log.entries) if transformation_log else 0
    transformations_record = TransformationSummaryRecord(
        applied=applied,
        entry_count=entry_count,
        entries_hash=entries_hash,
    )

    # Compute geometry hash
    geometry_hash = sha256_of_file(geometry_path)

    # Create the ProjectFile (two-pass for self-hash)
    created_utc = datetime.now(UTC)

    # Pass 1: build dict with project_hash=""
    import audio_musical_road

    project_dict = {
        "schema_version": "1.0",
        "created_utc": created_utc,
        "software_version": audio_musical_road.__version__,
        "project_hash": "",  # placeholder
        "source": source_record.model_dump(mode="json"),
        "design_parameters": design_record.model_dump(mode="json", exclude_unset=True),
        "calibration": calibration_record.model_dump(mode="json"),
        "constraints": constraints_record.model_dump(mode="json"),
        "transformations": transformations_record.model_dump(mode="json"),
        "geometry_path": geometry_rel,
        "geometry_hash": geometry_hash,
        "safety_notice": get_safety_banner(),
    }

    # Compute self-hash EXCLUDING created_utc from the hashed payload
    # We hash all fields except project_hash AND created_utc
    hash_payload = {
        k: v for k, v in project_dict.items() if k not in ("project_hash", "created_utc")
    }
    project_hash = sha256_of_json(hash_payload)

    # Pass 2: create final ProjectFile with the computed hash
    project_dict["project_hash"] = project_hash
    project = ProjectFile.model_validate(project_dict)

    return project
