from __future__ import annotations

import json

import typer

from audio_musical_road import __version__
from audio_musical_road.constraints import (
    DesignParameters,
    OptimizeStatus,
    check_layout,
    optimize,
)
from audio_musical_road.errors import (
    InfeasibleFrequencyError,
    MissingFileError,
    NoteTooShortError,
    ReproducibilityError,
)
from audio_musical_road.export import render_svg, write_chainage_csv
from audio_musical_road.geometry.layout import compile_layout
from audio_musical_road.melody.ingest import read_melody
from audio_musical_road.physics.calibration import DEFAULT_CALIBRATION_FACTOR
from audio_musical_road.physics.units import kmh_to_m_s, mm_to_m
from audio_musical_road.project import build_project, load_project, save_project
from audio_musical_road.project.reproduce import reproduce
from audio_musical_road.safety import get_safety_banner

app = typer.Typer(
    name="road",
    help="Audio-to-Musical-Road Engineering System",
)


@app.callback()
def main() -> None:
    """Audio-to-Musical-Road Engineering System."""
    pass


@app.command(name="version")
def version_cmd() -> None:
    """Print version and safety banner."""
    typer.echo(f"audio-musical-road {__version__}")
    typer.echo(get_safety_banner())


melody_app = typer.Typer(name="melody", help="Melody validation and inspection")
app.add_typer(melody_app)


@melody_app.command(name="validate")
def melody_validate(path: str) -> None:
    """Validate a melody file (CSV or JSON) and print a summary.

    Args:
        path: Path to melody file (.csv or .json).
    """
    from pathlib import Path

    melody_path = Path(path)
    try:
        melody = read_melody(melody_path)
    except ValueError as e:
        typer.echo(f"Validation error: {e}", err=True)
        raise typer.Exit(code=1) from None

    total_duration = melody.events[-1].start_time_s + melody.events[-1].duration_s
    pitches = [e.pitch_hz for e in melody.events]
    min_pitch = min(pitches)
    max_pitch = max(pitches)

    # Count warnings (short notes)
    warning_count = sum(1 for e in melody.events if e.duration_s < 0.1)

    typer.echo(f"source: {melody.source}")
    typer.echo(f"event count: {len(melody.events)}")
    typer.echo(f"total duration: {total_duration:.3f} s")
    typer.echo(f"pitch range: {min_pitch:.3f} - {max_pitch:.3f} Hz")
    typer.echo(f"first note: {melody.events[0].id} ({melody.events[0].pitch_hz:.3f} Hz)")
    typer.echo(f"last note: {melody.events[-1].id} ({melody.events[-1].pitch_hz:.3f} Hz)")
    typer.echo(f"warning count: {warning_count}")


@app.command(name="compile")
def compile_cmd(
    melody_path: str,
    speed_kmh: float = typer.Option(..., "--speed-kmh", help="Vehicle speed in km/h"),
    width_mm: float = typer.Option(..., "--width-mm", help="Groove width in mm"),
    depth_mm: float = typer.Option(..., "--depth-mm", help="Groove depth in mm"),
    calibration_factor: float = typer.Option(
        DEFAULT_CALIBRATION_FACTOR, "--calibration-factor", help="Calibration factor k"
    ),
    out: str = typer.Option(..., "--out", help="Output directory"),
    force: bool = typer.Option(False, "--force", help="Overwrite existing chainage.csv"),
    project_out: str | None = typer.Option(
        None, "--project-out", help="Output directory for project.json and associated files"
    ),
    svg: str | None = typer.Option(
        None, "--svg", help="Path to render layout SVG (requires --project-out)"
    ),
) -> None:
    """Compile a melody into a road groove layout and write chainage.csv.

    Args:
        melody_path: Path to melody file (.csv or .json).
        speed_kmh: Vehicle speed in km/h.
        width_mm: Groove width in mm.
        depth_mm: Groove depth in mm.
        calibration_factor: Dimensionless calibration factor k (default 1.0).
        out: Output directory for chainage.csv.
        force: Overwrite existing chainage.csv if present.
        project_out: If set, write project.json and associated files to this directory.
        svg: If set, render layout SVG to this path (requires --project-out).
    """
    from pathlib import Path

    # Validate svg requires project_out
    if svg is not None and project_out is None:
        typer.echo("--svg requires --project-out", err=True)
        raise typer.Exit(code=1)

    # Read melody
    try:
        melody = read_melody(Path(melody_path))
    except ValueError as e:
        typer.echo(f"Melody error: {e}", err=True)
        raise typer.Exit(code=1) from None

    # Convert to SI
    speed_m_s = kmh_to_m_s(speed_kmh)
    groove_width_m = mm_to_m(width_mm)
    depth_m = mm_to_m(depth_mm)

    # Compile layout
    try:
        layout = compile_layout(
            melody=melody,
            speed_m_s=speed_m_s,
            groove_width_m=groove_width_m,
            depth_m=depth_m,
            calibration_factor=calibration_factor,
        )
    except NoteTooShortError as e:
        typer.echo(f"NoteTooShortError: {e}", err=True)
        typer.echo("Hint: try --speed-kmh higher or lengthen the offending note", err=True)
        raise typer.Exit(code=1) from None
    except InfeasibleFrequencyError as e:
        typer.echo(f"InfeasibleFrequencyError: {e}", err=True)
        raise typer.Exit(code=1) from None
    except Exception as e:
        typer.echo(f"Compilation error: {e}", err=True)
        raise typer.Exit(code=1) from None

    # Run constraint checker
    params = DesignParameters(
        target_speed_m_s=speed_m_s,
        groove_width_m=groove_width_m,
        groove_depth_m=depth_m,
        road_length_budget_m=None,
    )
    report = check_layout(layout, params, melody)

    # Handle hard failures
    if not report.passed:
        for failure in report.hard_failures:
            typer.echo(f"HARD  {failure.rule_name}: {failure.message}", err=True)
        raise typer.Exit(code=1) from None

    # Handle warnings
    for warning in report.warnings:
        typer.echo(f"WARN  {warning.rule_name}: {warning.message}", err=True)

    # Write chainage.csv
    output_dir = Path(out)
    output_dir.mkdir(parents=True, exist_ok=True)
    chainage_path = output_dir / "chainage.csv"

    try:
        hash_val = write_chainage_csv(layout, chainage_path, overwrite=force)
    except FileExistsError:
        typer.echo(f"File exists: {chainage_path} (use --force to overwrite)", err=True)
        raise typer.Exit(code=1) from None

    # If project_out is set, build and write project.json
    project = None
    if project_out is not None:
        project_out_dir = Path(project_out)
        project_out_dir.mkdir(parents=True, exist_ok=True)

        # Copy source melody file to project directory for reproducibility
        source_path = Path(melody_path)
        project_source_path = project_out_dir / source_path.name
        import shutil
        shutil.copy2(source_path, project_source_path)

        # For now, we build a minimal project without full transcription data
        # since this is a manual melody compile
        from audio_musical_road.constraints.log import TransformationLog
        from audio_musical_road.physics.calibration import CalibrationParameters

        calibration = CalibrationParameters(
            factor=calibration_factor,
            source="default",
            notes=None,
        )

        # Empty transformation log for manual compile
        transformation_log = TransformationLog(
            entries=(),
            initial_hard_failures=0,
            final_hard_failures=0,
            rejections=(),
        )

        # Estimator track is None for manual
        estimator_track = None

        try:
            project = build_project(
                source_path=project_source_path,
                melody=melody,
                confirmation=None,  # manual source
                design_parameters=params,
                calibration=calibration,
                layout=layout,
                checker_report=report,
                transformation_log=transformation_log,
                geometry_path=chainage_path,
                estimator_track=estimator_track,
                output_dir=project_out_dir,
            )
        except Exception as e:
            typer.echo(f"Project build error: {e}", err=True)
            raise typer.Exit(code=1) from None

        # Write project.json
        project_json_path = project_out_dir / "project.json"
        try:
            save_project(project, project_json_path)
        except Exception as e:
            typer.echo(f"Failed to write project.json: {e}", err=True)
            raise typer.Exit(code=1) from None

        # Render SVG if requested
        if svg is not None:
            svg_path = Path(svg)
            try:
                svg_hash = render_svg(layout, project, svg_path, overwrite=force)
                typer.echo(f"SVG rendered: {svg_path} (sha256: {svg_hash})")
            except FileExistsError:
                typer.echo(f"File exists: {svg_path} (use --force to overwrite)", err=True)
                raise typer.Exit(code=1) from None
            except Exception as e:
                typer.echo(f"SVG render error: {e}", err=True)
                raise typer.Exit(code=1) from None

    # Print summary
    _ = sum(len(s.grooves) for s in layout.segments)
    spacings = [s.spacing_m for s in layout.segments]
    frequencies = [s.event.pitch_hz * calibration_factor for s in layout.segments]
    repetitions = [s.repetition_distance_m for s in layout.segments]

    typer.echo(f"segments:            {len(layout.segments)}")
    typer.echo(f"transitions:         {len(layout.transitions)}")
    typer.echo(f"total length:        {layout.total_length_m:.3f} m")
    typer.echo(f"min/max spacing:     {min(spacings):.6f} / {max(spacings):.6f} m")
    typer.echo(f"min/max frequency:   {min(frequencies):.3f} / {max(frequencies):.3f} Hz")
    typer.echo(f"min/max repetition:  {min(repetitions):.6f} / {max(repetitions):.6f} m")
    typer.echo(
        f"constraints:         {len(report.hard_failures)} hard, {len(report.warnings)} soft"
    )
    typer.echo(f"chainage sha256:     {hash_val}")

    # Print safety banner to stderr unconditionally
    typer.echo(get_safety_banner(), err=True)


@app.command(name="optimize")
def optimize_cmd(
    melody_path: str,
    speed_kmh: float = typer.Option(..., "--speed-kmh", help="Vehicle speed in km/h"),
    width_mm: float = typer.Option(..., "--width-mm", help="Groove width in mm"),
    depth_mm: float = typer.Option(..., "--depth-mm", help="Groove depth in mm"),
    calibration_factor: float = typer.Option(
        DEFAULT_CALIBRATION_FACTOR, "--calibration-factor", help="Calibration factor k"
    ),
    budget_m: float = typer.Option(None, "--budget-m", help="Road length budget in metres"),
    out: str = typer.Option(..., "--out", help="Output directory"),
    force: bool = typer.Option(False, "--force", help="Overwrite existing files"),
) -> None:
    """Optimize a melody to satisfy constraints and write output files.

    Args:
        melody_path: Path to melody file (.csv or .json).
        speed_kmh: Vehicle speed in km/h.
        width_mm: Groove width in mm.
        depth_mm: Groove depth in mm.
        calibration_factor: Dimensionless calibration factor k (default 1.0).
        budget_m: Road length budget in metres (optional).
        out: Output directory.
        force: Overwrite existing files if present.
    """
    from pathlib import Path

    # Read melody
    try:
        melody = read_melody(Path(melody_path))
    except ValueError as e:
        typer.echo(f"Melody error: {e}", err=True)
        raise typer.Exit(code=1) from None

    # Convert to SI
    speed_m_s = kmh_to_m_s(speed_kmh)
    groove_width_m = mm_to_m(width_mm)
    depth_m = mm_to_m(depth_mm)

    # Build design parameters
    params = DesignParameters(
        target_speed_m_s=speed_m_s,
        groove_width_m=groove_width_m,
        groove_depth_m=depth_m,
        road_length_budget_m=budget_m,
    )

    # Run optimizer
    try:
        result = optimize(melody, params, max_iterations=100)
    except Exception as e:
        typer.echo(f"Optimization error: {e}", err=True)
        raise typer.Exit(code=1) from None

    # Handle result based on status
    if result.status == OptimizeStatus.OK:
        typer.echo("already feasible")
        raise typer.Exit(code=0)

    elif result.status == OptimizeStatus.OPTIMIZED:
        # Print transformation log table
        typer.echo("transformations:")
        for entry in result.log.entries:
            orig = entry.original_value if entry.original_value is not None else "-"
            new = entry.new_value if entry.new_value is not None else "-"
            typer.echo(
                f"  {entry.transform_type:15s} {entry.event_id:10s} "
                f"{entry.parameter:12s} {orig} -> {new}  ({entry.reason})"
            )

        # Write outputs
        output_dir = Path(out)
        output_dir.mkdir(parents=True, exist_ok=True)

        chainage_path = output_dir / "chainage.csv"
        try:
            assert result.layout is not None
            hash_val = write_chainage_csv(result.layout, chainage_path, overwrite=force)
        except FileExistsError:
            typer.echo(f"File exists: {chainage_path} (use --force to overwrite)", err=True)
            raise typer.Exit(code=1) from None

        # Write transformations.json
        trans_path = output_dir / "transformations.json"
        try:
            trans_path.write_text(json.dumps(result.log.to_dict(), indent=2), encoding="utf-8")
        except FileExistsError:
            typer.echo(f"File exists: {trans_path} (use --force to overwrite)", err=True)
            raise typer.Exit(code=1) from None

        typer.echo(f"chainage sha256:     {hash_val}")
        raise typer.Exit(code=0)

    elif result.status == OptimizeStatus.NEEDS_SPEED_CHANGE:
        typer.echo(f"cannot make feasible at current speed: {result.recommendation}", err=True)
        raise typer.Exit(code=2)

    else:  # INFEASIBLE
        typer.echo("cannot make feasible", err=True)
        if result.layout is not None and result.melody is not None:
            for failure in check_layout(result.layout, params, result.melody).hard_failures:
                typer.echo(f"  HARD  {failure.rule_name}: {failure.message}", err=True)
        raise typer.Exit(code=1)


@app.command(name="export")
def export_cmd(
    project_path: str,
    out: str = typer.Option(..., "--out", help="Output directory for layout.svg"),
    force: bool = typer.Option(False, "--force", help="Overwrite existing layout.svg"),
) -> None:
    """Export layout.svg from a project.json file.

    Args:
        project_path: Path to project.json.
        out: Output directory.
        force: Overwrite existing layout.svg if present.
    """
    from pathlib import Path

    from audio_musical_road.geometry.layout import compile_layout
    from audio_musical_road.melody.ingest import read_melody
    from audio_musical_road.physics.calibration import CalibrationParameters

    project_file = Path(project_path)
    if not project_file.exists():
        typer.echo(f"Project file not found: {project_file}", err=True)
        raise typer.Exit(code=1)

    # Load project
    try:
        project = load_project(project_file)
    except Exception as e:
        typer.echo(f"Failed to load project: {e}", err=True)
        raise typer.Exit(code=1) from None

    # Check if project has geometry data
    if not project.geometry_path:
        typer.echo("Project has no geometry data", err=True)
        raise typer.Exit(code=1)

    # Reconstruct melody from source
    project_dir = project_file.parent
    source_path = project_dir / project.source.source_path
    if not source_path.exists():
        typer.echo(f"Source melody not found: {source_path}", err=True)
        raise typer.Exit(code=1)

    try:
        melody = read_melody(source_path)
    except Exception as e:
        typer.echo(f"Failed to read melody: {e}", err=True)
        raise typer.Exit(code=1) from None

    # Recompile layout from project parameters
    calibration = CalibrationParameters(
        factor=project.calibration.factor,
        source=project.calibration.source,
        notes=project.calibration.notes,
    )

    try:
        layout = compile_layout(
            melody=melody,
            speed_m_s=project.design_parameters.target_speed_m_s,
            groove_width_m=project.design_parameters.groove_width_m,
            depth_m=project.design_parameters.groove_depth_m,
            calibration_factor=calibration.factor,
        )
    except Exception as e:
        typer.echo(f"Layout compilation failed: {e}", err=True)
        raise typer.Exit(code=1) from None

    # Render SVG
    output_dir = Path(out)
    output_dir.mkdir(parents=True, exist_ok=True)
    svg_path = output_dir / "layout.svg"

    try:
        svg_hash = render_svg(layout, project, svg_path, overwrite=force)
    except FileExistsError:
        typer.echo(f"File exists: {svg_path} (use --force to overwrite)", err=True)
        raise typer.Exit(code=1) from None
    except Exception as e:
        typer.echo(f"SVG render error: {e}", err=True)
        raise typer.Exit(code=1) from None

    typer.echo(f"exported {svg_path} (sha256 {svg_hash})")


@app.command(name="reproduce")
def reproduce_cmd(
    project_path: str,
    strict: bool = typer.Option(True, "--strict/--no-strict", help="Exit with error on mismatch"),
    report: bool = typer.Option(False, "--report", help="Print ReproduceResult as JSON and exit 0"),
) -> None:
    """Reproduce a project from its project.json file.

    Args:
        project_path: Path to project.json.
        strict: If True, exit 1 on mismatch. If False, exit 0 always.
        report: Print ReproduceResult as JSON and exit 0 regardless of match.
    """
    from pathlib import Path

    project_file = Path(project_path)
    if not project_file.exists():
        typer.echo(f"Project file not found: {project_file}", err=True)
        raise typer.Exit(code=1)

    try:
        result = reproduce(project_file, strict=True)
    except (ReproducibilityError, MissingFileError) as e:
        typer.echo(f"Reproducibility error: {e}", err=True)
        raise typer.Exit(code=1) from None
    except Exception as e:
        typer.echo(f"Reproduce error: {e}", err=True)
        raise typer.Exit(code=1) from None

    if report:
        # Print as JSON
        import json
        result_dict = {
            "matched": result.matched,
            "project_hash_expected": result.project_hash_expected,
            "project_hash_actual": result.project_hash_actual,
            "mismatched_links": list(result.mismatched_links),
            "details": result.details,
        }
        typer.echo(json.dumps(result_dict, indent=2))
        raise typer.Exit(code=0)

    if result.matched:
        typer.echo(f"reproduced exactly: {result.project_hash_expected[:12]}")
        raise typer.Exit(code=0)
    else:
        typer.echo(result.details, err=True)
        if strict:
            raise typer.Exit(code=1)
        else:
            raise typer.Exit(code=0)