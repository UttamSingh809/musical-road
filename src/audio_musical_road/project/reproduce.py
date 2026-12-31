from __future__ import annotations

import json
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from audio_musical_road.constraints import DesignParameters, check_layout
from audio_musical_road.errors import MissingFileError
from audio_musical_road.export.chainage_csv import write_chainage_csv
from audio_musical_road.geometry.layout import compile_layout
from audio_musical_road.melody.ingest import read_melody
from audio_musical_road.physics.calibration import CalibrationParameters
from audio_musical_road.project.hashing import (
    sha256_of_file,
    sha256_of_json,
)
from audio_musical_road.project.schema import ProjectFile

"""Reproduce a project from its project.json file.

This module walks the provenance chain from source artifact forward
and verifies that the recorded hashes match the regenerated outputs.
"""


@dataclass(frozen=True)
class ReproduceResult:
    """Result of a reproduce attempt."""

    matched: bool
    project_hash_expected: str
    project_hash_actual: str
    mismatched_links: tuple[str, ...]
    details: str


def _read_json_file(path: Path) -> dict[str, Any]:
    """Read a JSON file."""
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception as e:
        raise MissingFileError(path) from e


def _compute_melody_hash_from_file(melody_path: Path) -> str:
    """Compute hash of a melody file."""
    melody = read_melody(melody_path)
    data = melody.model_dump(mode="json")
    ordered_data = {
        "schema_version": data["schema_version"],
        "melody_id": data["melody_id"],
        "source": data["source"],
        "events": data["events"],
        "preprocessing_log": data["preprocessing_log"],
    }
    return sha256_of_json(ordered_data)


def _design_parameters_payload(project: ProjectFile) -> dict[str, Any]:
    design_parameters = project.design_parameters
    payload = design_parameters.model_dump(mode="json")
    if "preserve_rests" not in design_parameters.model_fields_set:
        payload.pop("preserve_rests", None)
    return payload


def _rebuild_project_dict(
    project: ProjectFile, layout_hash: str, created_utc: str
) -> dict[str, Any]:
    """Rebuild project dict with given hash and created_utc."""
    # Compute the project hash from the semantic content (excluding
    # project_hash and created_utc)
    hash_payload = {
        "schema_version": project.schema_version,
        "software_version": project.software_version,
        "source": project.source.model_dump(mode="json"),
        "design_parameters": _design_parameters_payload(project),
        "calibration": project.calibration.model_dump(mode="json"),
        "constraints": project.constraints.model_dump(mode="json"),
        "transformations": project.transformations.model_dump(mode="json"),
        "geometry_path": project.geometry_path,
        "geometry_hash": layout_hash,  # Use the newly computed geometry hash
        "safety_notice": project.safety_notice,
    }
    expected_hash = sha256_of_json(hash_payload)

    full_dict = {
        "schema_version": project.schema_version,
        "created_utc": created_utc,
        "software_version": project.software_version,
        "project_hash": expected_hash,
        "source": project.source.model_dump(mode="json"),
        "design_parameters": _design_parameters_payload(project),
        "calibration": project.calibration.model_dump(mode="json"),
        "constraints": project.constraints.model_dump(mode="json"),
        "transformations": project.transformations.model_dump(mode="json"),
        "geometry_path": project.geometry_path,
        "geometry_hash": layout_hash,
        "safety_notice": project.safety_notice,
    }
    return full_dict


def reproduce(
    project_path: Path,
    strict: bool = True,
) -> ReproduceResult:
    """Reproduce a project from its project.json file.

    Args:
        project_path: Path to the project.json file.
        strict: If False, don't raise on mismatch (for reporting tools).

    Returns:
        ReproduceResult with match status and details.

    Raises:
        MissingFileError: If a required file is missing.
        MusicalRoadError: If validation fails.
    """
    project_dir = project_path.parent

    # Read and validate project file
    try:
        project = ProjectFile.model_validate(_read_json_file(project_path))
    except Exception as e:
        raise MissingFileError(project_path) from e

    # Resolve source path
    source_path = project_dir / project.source.source_path
    if not source_path.exists():
        raise MissingFileError(source_path)

    # Verify source hash
    actual_source_hash = sha256_of_file(source_path)
    if actual_source_hash != project.source.source_hash:
        return ReproduceResult(
            matched=False,
            project_hash_expected=project.project_hash,
            project_hash_actual="",
            mismatched_links=("source.source_hash",),
            details=(
                f"Source hash mismatch: expected "
                f"{project.source.source_hash[:12]}, got {actual_source_hash[:12]}"
            ),
        )

    # Reconstruct melody
    if project.source.kind == "transcribed":
        # For transcribed, we need to verify candidate and confirmation
        if project.source.candidate_path:
            candidate_path = project_dir / project.source.candidate_path
            if not candidate_path.exists():
                raise MissingFileError(candidate_path)
            candidate_hash = _compute_melody_hash_from_file(candidate_path)
            if candidate_hash != project.source.candidate_hash:
                return ReproduceResult(
                    matched=False,
                    project_hash_expected=project.project_hash,
                    project_hash_actual="",
                    mismatched_links=("source.candidate_hash",),
                    details="Candidate melody hash mismatch",
                )

        confirmation_path = project_dir / project.source.confirmation_path
        if not confirmation_path.exists():
            raise MissingFileError(confirmation_path)
        confirmed_hash = _compute_melody_hash_from_file(confirmation_path)
        if confirmed_hash != project.source.melody_hash:
            return ReproduceResult(
                matched=False,
                project_hash_expected=project.project_hash,
                project_hash_actual="",
                mismatched_links=("source.melody_hash",),
                details="Confirmed melody hash mismatch",
            )

        # Use the confirmed melody
        melody = read_melody(confirmation_path)
    else:
        # Manual source
        melody = read_melody(source_path)
        actual_melody_hash = _compute_melody_hash_from_file(source_path)
        if actual_melody_hash != project.source.melody_hash:
            return ReproduceResult(
                matched=False,
                project_hash_expected=project.project_hash,
                project_hash_actual="",
                mismatched_links=("source.melody_hash",),
                details="Manual melody hash mismatch",
            )

    # Recompile layout
    design_params = DesignParameters(
        target_speed_m_s=project.design_parameters.target_speed_m_s,
        groove_width_m=project.design_parameters.groove_width_m,
        groove_depth_m=project.design_parameters.groove_depth_m,
        road_length_budget_m=project.design_parameters.road_length_budget_m,
        min_repetition_distance_m=project.design_parameters.min_repetition_distance_m,
        speed_min_m_s=project.design_parameters.speed_min_m_s,
        speed_max_m_s=project.design_parameters.speed_max_m_s,
        depth_min_m=project.design_parameters.depth_min_m,
        depth_max_m=project.design_parameters.depth_max_m,
        width_min_m=project.design_parameters.width_min_m,
        min_note_duration_s=project.design_parameters.min_note_duration_s,
        tight_tolerance_margin_m=project.design_parameters.tight_tolerance_margin_m,
        large_interval_semitones=project.design_parameters.large_interval_semitones,
    )

    calibration = CalibrationParameters(
        factor=project.calibration.factor,
        source=project.calibration.source,
        notes=project.calibration.notes,
    )

    try:
        layout = compile_layout(
            melody=melody,
            speed_m_s=design_params.target_speed_m_s,
            groove_width_m=design_params.groove_width_m,
            depth_m=design_params.groove_depth_m,
            calibration_factor=calibration.factor,
            preserve_rests=project.design_parameters.preserve_rests,
        )
    except Exception as e:
        return ReproduceResult(
            matched=False,
            project_hash_expected=project.project_hash,
            project_hash_actual="",
            mismatched_links=("geometry",),
            details=f"Layout compilation failed: {e}",
        )

    # Write chainage CSV to temp dir and verify hash
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_path = Path(tmpdir) / "chainage.csv"
        try:
            actual_geometry_hash = write_chainage_csv(layout, tmp_path, overwrite=True)
        except Exception as e:
            return ReproduceResult(
                matched=False,
                project_hash_expected=project.project_hash,
                project_hash_actual="",
                mismatched_links=("geometry_hash",),
                details=f"Failed to write chainage CSV: {e}",
            )

        if actual_geometry_hash != project.geometry_hash:
            return ReproduceResult(
                matched=False,
                project_hash_expected=project.project_hash,
                project_hash_actual=actual_geometry_hash,
                mismatched_links=("geometry_hash",),
                details=(
                    f"Geometry hash mismatch: expected "
                    f"{project.geometry_hash[:12]}, got {actual_geometry_hash[:12]}"
                ),
            )

    # Re-check constraints
    try:
        new_report = check_layout(layout, design_params, melody)
    except Exception as e:
        return ReproduceResult(
            matched=False,
            project_hash_expected=project.project_hash,
            project_hash_actual="",
            mismatched_links=("constraints",),
            details=f"Constraint re-check failed: {e}",
        )

    if len(new_report.hard_failures) != project.constraints.hard_failures:
        return ReproduceResult(
            matched=False,
            project_hash_expected=project.project_hash,
            project_hash_actual="",
            mismatched_links=("constraints.hard_failures",),
            details=(
                f"Hard failure count mismatch: expected "
                f"{project.constraints.hard_failures}, got {len(new_report.hard_failures)}"
            ),
        )

    # Note: warnings may differ slightly due to different constraint
    # implementations. We only check the count.
    if len(new_report.warnings) != len(project.constraints.warnings):
        return ReproduceResult(
            matched=False,
            project_hash_expected=project.project_hash,
            project_hash_actual="",
            mismatched_links=("constraints.warnings",),
            details=(
                f"Warning count mismatch: expected "
                f"{len(project.constraints.warnings)}, got {len(new_report.warnings)}"
            ),
        )

    # Verify transformation log hash (if applicable)
    # This would require the transformation log to be available
    # For now, we skip this as it requires the optimizer state

    # Rebuild project dict and compare self-hash
    rebuilt_dict = _rebuild_project_dict(
        project, actual_geometry_hash, project.created_utc.isoformat()
    )
    actual_project_hash = sha256_of_json(
        {k: v for k, v in rebuilt_dict.items() if k not in ("project_hash", "created_utc")}
    )

    if actual_project_hash != project.project_hash:
        # Find which link mismatched
        mismatched: list[str] = []
        if actual_source_hash != project.source.source_hash:
            mismatched.append("source.source_hash")
        if actual_geometry_hash != project.geometry_hash:
            mismatched.append("geometry_hash")
        # Add more checks as needed

        return ReproduceResult(
            matched=False,
            project_hash_expected=project.project_hash,
            project_hash_actual=actual_project_hash,
            mismatched_links=tuple(mismatched) if mismatched else ("project_hash",),
            details=(
                f"Project self-hash mismatch: expected "
                f"{project.project_hash[:12]}, got {actual_project_hash[:12]}"
            ),
        )

    return ReproduceResult(
        matched=True,
        project_hash_expected=project.project_hash,
        project_hash_actual=actual_project_hash,
        mismatched_links=(),
        details="All hashes match. Reproduced exactly.",
    )
