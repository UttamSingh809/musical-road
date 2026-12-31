"""Orchestration helpers for the local web API.

Every function here calls an existing core function. This module contains no
physics, geometry, segmentation, hashing, constraint, or DXF implementation.
"""

from __future__ import annotations

import json
import math
import shutil
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import cast

from audio_musical_road.constraints import DesignParameters, check_layout
from audio_musical_road.constraints.log import TransformationLog
from audio_musical_road.constraints.results import CheckerReport
from audio_musical_road.errors import (
    ConfirmationRequiredError,
    MusicalRoadError,
    ReproducibilityError,
)
from audio_musical_road.export.chainage_csv import write_chainage_csv
from audio_musical_road.export.dxf import write_dxf
from audio_musical_road.export.svg import render_svg
from audio_musical_road.geometry.layout import Layout, compile_layout
from audio_musical_road.melody.ingest import read_melody, write_melody_json
from audio_musical_road.melody.schemas import Melody, PreprocessingStep
from audio_musical_road.physics.calibration import DEFAULT_CALIBRATION_FACTOR, CalibrationParameters
from audio_musical_road.physics.units import kmh_to_m_s, mm_to_m
from audio_musical_road.project import build_project, load_project, save_project
from audio_musical_road.project.acknowledgment import (
    ReviewerAcknowledgment,
    read_acknowledgment,
    verify_acknowledgment,
)
from audio_musical_road.project.confirmation import melody_hash, read_confirmation_pair
from audio_musical_road.project.schema import ProjectFile
from audio_musical_road.transcribe.estimators.base import PitchTrack
from audio_musical_road.transcribe.pipeline import CandidateMelody, transcribe_audio


@dataclass(frozen=True)
class TranscriptionResult:
    """Candidate and inspection artifacts written for one run."""

    run_id: str
    candidate: Melody
    inspection: dict[str, object]
    unvoiced_frame_count: int
    short_note_rejection_count: int
    warnings: tuple[str, ...]
    audio_file: str


@dataclass(frozen=True)
class TranscribedInputs:
    """Confirmed transcribed inputs prepared for compilation."""

    candidate: Melody
    confirmed: Melody
    track: PitchTrack
    source_path: Path


@dataclass(frozen=True)
class ManualInputs:
    """Manual melody prepared for compilation."""

    melody: Melody
    source_path: Path


def _write_json(path: Path, payload: dict[str, object]) -> None:
    path.write_text(json.dumps(payload, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def _read_json(path: Path) -> dict[str, object]:
    try:
        raw: object = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ConfirmationRequiredError(
            f"JSON file {path} is invalid: {exc} — restore the run artifacts"
        ) from exc
    if not isinstance(raw, dict):
        raise ConfirmationRequiredError(f"JSON file {path} must contain an object")
    return cast(dict[str, object], raw)


def _events_equal(left: Melody, right: Melody) -> bool:
    """Compare the musical content of two melodies (ignoring metadata timestamps)."""
    if len(left.events) != len(right.events):
        return False
    for left_event, right_event in zip(left.events, right.events, strict=False):
        if (
            left_event.id,
            left_event.source,
            left_event.pitch_hz,
            left_event.midi_note,
            left_event.start_time_s,
            left_event.duration_s,
            left_event.confidence,
            left_event.voicing_flag,
            left_event.edited_by_user,
        ) != (
            right_event.id,
            right_event.source,
            right_event.pitch_hz,
            right_event.midi_note,
            right_event.start_time_s,
            right_event.duration_s,
            right_event.confidence,
            right_event.voicing_flag,
            right_event.edited_by_user,
        ):
            return False
    return True


def transcribe_to_run(
    *,
    audio_path: Path,
    run_dir: Path,
    run_id: str,
    estimator_name: str,
    hop_length: int,
    min_note_duration_s: float,
) -> TranscriptionResult:
    """Transcribe an upload and write only the candidate and inspection files.

    The source audio is saved in the isolated run directory. No
    confirmed_melody.json or confirmation.json is written by this function.
    """
    result: CandidateMelody = transcribe_audio(
        audio_path,
        estimator_name=estimator_name,
        hop_length=hop_length,
        min_note_duration_s=min_note_duration_s,
    )
    candidate_path = run_dir / "candidate_melody.json"
    write_melody_json(result.melody, candidate_path)

    audio_file = audio_path.name
    inspection: dict[str, object] = {
        "path": audio_file,
        "duration_s": result.inspection.duration_s,
        "original_sample_rate_hz": result.inspection.original_sample_rate_hz,
        "original_channels": result.inspection.original_channels,
        "canonical_sample_rate_hz": result.inspection.canonical_sample_rate_hz,
        "clipped": result.inspection.clipped,
        "silence_ranges_s": [
            [start_s, end_s] for start_s, end_s in result.inspection.silence_ranges_s
        ],
        "sha256": result.inspection.sha256,
        "unvoiced_frame_count": result.unvoiced_frame_count,
        "short_note_rejection_count": result.short_note_rejection_count,
        "warnings": list(result.warnings),
        "estimator_name": estimator_name,
        "estimator_version": result.track.estimator_version,
        "hop_length": hop_length,
        "min_note_duration_s": min_note_duration_s,
        "audio_file": audio_file,
    }
    _write_json(run_dir / "inspection.json", inspection)

    return TranscriptionResult(
        run_id=run_id,
        candidate=result.melody,
        inspection=inspection,
        unvoiced_frame_count=result.unvoiced_frame_count,
        short_note_rejection_count=result.short_note_rejection_count,
        warnings=result.warnings,
        audio_file=audio_file,
    )


def _as_str(value: object, default: str) -> str:
    if isinstance(value, str):
        return value
    return default


def _as_int(value: object, default: int) -> int:
    if isinstance(value, bool):
        return default
    if isinstance(value, int):
        return value
    if isinstance(value, float) and value.is_integer():
        return int(value)
    if isinstance(value, str):
        try:
            return int(value.strip())
        except ValueError:
            return default
    return default


def _as_float(value: object, default: float) -> float:
    if isinstance(value, bool):
        return default
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        try:
            return float(value.strip())
        except ValueError:
            return default
    return default


def _load_transcription_inputs(run_dir: Path) -> tuple[Melody, dict[str, object]]:
    inspection_path = run_dir / "inspection.json"
    if not inspection_path.is_file():
        raise ConfirmationRequiredError(
            f"inspection file not found for run {run_dir.name} — re-run transcription"
        )
    inspection = _read_json(inspection_path)
    candidate_path = run_dir / "candidate_melody.json"
    if not candidate_path.is_file():
        raise ConfirmationRequiredError(
            f"candidate melody not found for run {run_dir.name} — re-run transcription"
        )
    return read_melody(candidate_path), inspection


def create_transposed_candidate(
    *,
    source_run_dir: Path,
    destination_run_dir: Path,
    semitones: int,
) -> Melody:
    """Create a logged, unconfirmed transposed candidate in a fresh run.

    The source audio and inspection metadata are copied so compilation can
    re-derive and verify the original transcription. Confirmation artifacts
    are never copied or created.
    """
    candidate, inspection = _load_transcription_inputs(source_run_dir)
    if candidate.source != "transcribed" or any(
        event.source != "transcribed" for event in candidate.events
    ):
        raise ConfirmationRequiredError(
            f"run {source_run_dir.name} is not a transcribed candidate — "
            "transpose only a melody produced by audio transcription"
        )

    inspection_path = source_run_dir / "inspection.json"
    audio_file = _as_str(inspection.get("audio_file"), "")
    if not audio_file or Path(audio_file).name != audio_file:
        raise ConfirmationRequiredError(
            f"inspection metadata for run {source_run_dir.name} has an invalid audio_file — "
            "restore the transcription artifacts"
        )
    source_audio = (source_run_dir / audio_file).resolve()
    if source_audio.parent != source_run_dir.resolve() or not source_audio.is_file():
        raise ConfirmationRequiredError(
            f"source audio {audio_file!r} not found in run {source_run_dir.name} — "
            "re-run transcription to restore the source"
        )

    factor = 2 ** (semitones / 12)
    events = [
        event.model_copy(
            update={
                "pitch_hz": event.pitch_hz * factor,
                "midi_note": None,
                "edited_by_user": True,
            }
        )
        for event in candidate.events
    ]
    step = PreprocessingStep(
        name="transpose",
        timestamp_utc=datetime.now(UTC),
        details={"semitones": semitones, "factor": factor},
    )
    transposed = Melody.model_validate(
        {
            **candidate.model_dump(),
            "events": [event.model_dump() for event in events],
            "preprocessing_log": [
                *candidate.preprocessing_log,
                step.model_dump(),
            ],
        }
    )

    shutil.copy2(inspection_path, destination_run_dir / "inspection.json")
    shutil.copy2(source_audio, destination_run_dir / audio_file)
    write_melody_json(transposed, destination_run_dir / "candidate_melody.json")
    return transposed


def _replay_transposition_steps(
    melody: Melody,
    steps: list[PreprocessingStep],
) -> Melody:
    """Replay and validate explicit transpose provenance on a candidate."""
    events = list(melody.events)
    for step in steps:
        if step.name != "transpose":
            continue
        semitones = step.details.get("semitones")
        factor = step.details.get("factor")
        if (
            type(semitones) is not int
            or semitones == 0
            or not -24 <= semitones <= 24
            or isinstance(factor, bool)
            or not isinstance(factor, (int, float))
            or not math.isfinite(factor)
            or factor <= 0
            or not math.isclose(
                factor,
                2 ** (semitones / 12),
                rel_tol=1e-12,
                abs_tol=0.0,
            )
        ):
            raise ConfirmationRequiredError(
                f"transposition provenance in melody {melody.melody_id!r} is invalid — "
                "restore a candidate created by /api/melody/transpose"
            )
        events = [
            event.model_copy(
                update={
                    "pitch_hz": event.pitch_hz * factor,
                    "midi_note": None,
                    "edited_by_user": True,
                }
            )
            for event in events
        ]
    return Melody.model_validate(
        {
            **melody.model_dump(),
            "events": [event.model_dump() for event in events],
        }
    )


def prepare_transcribed_compile(run_dir: Path) -> TranscribedInputs:
    """Load a confirmed pair and re-derive the estimator track for compilation.

    ``transcribe_audio`` embeds a wall-clock preprocessing timestamp, so the
    re-derived melody is compared on musical content (events), not on the
    full semantic hash. The track is then used by ``build_project`` for the
    transcribed source record.
    """
    candidate, confirmed, _record = read_confirmation_pair(
        run_dir / "candidate_melody.json",
        run_dir / "confirmed_melody.json",
        run_dir / "confirmation.json",
    )
    _stored_candidate, inspection = _load_transcription_inputs(run_dir)

    estimator_name = _as_str(inspection.get("estimator_name"), "pyin")
    hop_length = _as_int(inspection.get("hop_length"), 512)
    min_note_duration_s = _as_float(inspection.get("min_note_duration_s"), 0.08)
    audio_file = _as_str(inspection.get("audio_file"), "source_audio.wav")
    audio_path = run_dir / audio_file
    if not audio_path.is_file():
        raise ConfirmationRequiredError(
            f"source audio {audio_file!r} not found in run {run_dir.name} — "
            "re-run transcription to restore the source"
        )

    rederived = transcribe_audio(
        audio_path,
        estimator_name=estimator_name,
        hop_length=hop_length,
        min_note_duration_s=min_note_duration_s,
    )
    verified_candidate = _replay_transposition_steps(
        rederived.melody,
        _stored_candidate.preprocessing_log,
    )
    if not _events_equal(_stored_candidate, verified_candidate):
        raise ReproducibilityError(
            what="candidate melody",
            expected_hash=melody_hash(_stored_candidate),
            got_hash=melody_hash(verified_candidate),
        )

    compiled = run_dir / "compiled"
    compiled.mkdir(parents=True, exist_ok=True)
    shutil.copy2(run_dir / "candidate_melody.json", compiled / "candidate_melody.json")
    shutil.copy2(run_dir / "confirmed_melody.json", compiled / "confirmed_melody.json")
    shutil.copy2(run_dir / "confirmation.json", compiled / "confirmation.json")

    return TranscribedInputs(
        candidate=candidate,
        confirmed=confirmed,
        track=rederived.track,
        source_path=compiled / "confirmed_melody.json",
    )


def prepare_manual_compile(run_dir: Path, melody: Melody) -> ManualInputs:
    """Write a manual melody into the run and compiled directories."""
    compiled = run_dir / "compiled"
    compiled.mkdir(parents=True, exist_ok=True)
    source_path = compiled / "manual_melody.json"
    write_melody_json(melody, source_path)
    write_melody_json(melody, run_dir / "manual_melody.json")
    return ManualInputs(melody=melody, source_path=source_path)


def build_compiled_project(
    *,
    run_dir: Path,
    melody: Melody,
    confirmation: Melody | None,
    track: PitchTrack | None,
    source_path: Path,
    speed_kmh: float,
    width_mm: float,
    depth_mm: float,
    preserve_rests: bool = False,
) -> tuple[ProjectFile, Layout, CheckerReport]:
    """Build, save, and render a compiled project in ``<run_dir>/compiled``."""
    compiled = run_dir / "compiled"
    speed_m_s = kmh_to_m_s(speed_kmh)
    width_m = mm_to_m(width_mm)
    depth_m = mm_to_m(depth_mm)

    params = DesignParameters(
        target_speed_m_s=speed_m_s,
        groove_width_m=width_m,
        groove_depth_m=depth_m,
        road_length_budget_m=None,
    )
    calibration = CalibrationParameters(
        factor=DEFAULT_CALIBRATION_FACTOR,
        source="default",
        notes=None,
    )
    layout = compile_layout(
        melody=melody,
        speed_m_s=speed_m_s,
        groove_width_m=width_m,
        depth_m=depth_m,
        calibration_factor=calibration.factor,
        preserve_rests=preserve_rests,
    )
    report = check_layout(layout, params, melody)
    if not report.passed:
        details = "; ".join(
            f"{failure.rule_name}: {failure.message}" for failure in report.hard_failures
        )
        raise MusicalRoadError(
            f"constraint violations prevent compilation: {details} — "
            "adjust the melody or design parameters"
        )

    geometry_path = compiled / "grooves.csv"
    write_chainage_csv(layout, geometry_path, overwrite=True)

    transformation_log = TransformationLog(
        entries=(),
        initial_hard_failures=0,
        final_hard_failures=0,
        rejections=(),
    )
    project = build_project(
        source_path=source_path,
        melody=melody,
        confirmation=confirmation,
        design_parameters=params,
        calibration=calibration,
        layout=layout,
        checker_report=report,
        transformation_log=transformation_log,
        geometry_path=geometry_path,
        estimator_track=track,
        output_dir=compiled,
        preserve_rests=preserve_rests,
    )
    save_project(project, compiled / "project.json")
    render_svg(layout, project, compiled / "preview.svg", overwrite=True)
    return project, layout, report


def layout_from_project(project_path: Path) -> Layout:
    """Rebuild the layout from a compiled project's source and parameters."""
    project = load_project(project_path)
    project_dir = project_path.parent
    if project.source.kind == "transcribed":
        assert project.source.confirmation_path is not None
        melody = read_melody(project_dir / project.source.confirmation_path)
    else:
        melody = read_melody(project_dir / project.source.source_path)

    design = DesignParameters(**project.design_parameters.model_dump(exclude={"preserve_rests"}))
    calibration = CalibrationParameters(
        factor=project.calibration.factor,
        source=project.calibration.source,
        notes=project.calibration.notes,
    )
    return compile_layout(
        melody=melody,
        speed_m_s=design.target_speed_m_s,
        groove_width_m=design.groove_width_m,
        depth_m=design.groove_depth_m,
        calibration_factor=calibration.factor,
        preserve_rests=project.design_parameters.preserve_rests,
    )


def export_proposal_dxf(
    *,
    project_path: Path,
    reviewer: str,
    acknowledgment_text: str,
) -> tuple[Path, str, datetime]:
    """Verify reproducibility, bind an acknowledgment, and write proposal.dxf."""
    project = load_project(project_path)
    acknowledgment = ReviewerAcknowledgment(
        reviewer_name=reviewer.strip(),
        reviewer_role="Reviewer",
        acknowledged_utc=datetime.now(UTC),
        acknowledged_project_hash=project.project_hash,
        acknowledged_banner=project.safety_notice,
    )
    acknowledgment_path = project_path.parent / "acknowledgment.json"
    _write_json(
        acknowledgment_path,
        {
            "reviewer_name": acknowledgment.reviewer_name,
            "reviewer_role": acknowledgment.reviewer_role,
            "acknowledged_utc": acknowledgment.acknowledged_utc.isoformat(),
            "acknowledged_project_hash": acknowledgment.acknowledged_project_hash,
            "acknowledged_banner": acknowledgment.acknowledged_banner,
            "acknowledgment_text": acknowledgment_text,
        },
    )
    parsed = read_acknowledgment(acknowledgment_path)
    verify_acknowledgment(parsed, project)

    layout = layout_from_project(project_path)
    dxf_path = project_path.parent / "proposal.dxf"
    dxf_hash = write_dxf(
        project=project,
        layout=layout,
        acknowledgment=parsed,
        path=dxf_path,
        overwrite=True,
    )
    return dxf_path, dxf_hash, acknowledgment.acknowledged_utc
