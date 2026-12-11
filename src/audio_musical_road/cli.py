from __future__ import annotations

import json
import subprocess
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path
from typing import ParamSpec, TypeVar

import typer

from audio_musical_road import __version__
from audio_musical_road.cli_format import print_error
from audio_musical_road.constraints import (
    DesignParameters,
    OptimizeStatus,
    check_layout,
    optimize,
)
from audio_musical_road.errors import (
    ConfirmationRequiredError,
    DoctorError,
    MusicalRoadError,
)
from audio_musical_road.export import write_chainage_csv
from audio_musical_road.export.dxf import write_dxf
from audio_musical_road.export.svg import render_svg
from audio_musical_road.geometry.layout import compile_layout
from audio_musical_road.melody.ingest import read_melody
from audio_musical_road.physics.calibration import DEFAULT_CALIBRATION_FACTOR
from audio_musical_road.physics.units import kmh_to_m_s, mm_to_m
from audio_musical_road.project import build_project, load_project, save_project
from audio_musical_road.project.reproduce import reproduce
from audio_musical_road.safety import get_safety_banner
from audio_musical_road.validation import (
    SensitivityResult,
    compare_layout_to_benchmarks,
    compute_analytical_sensitivity,
    create_fem_packets_from_layout,
    fem_packet_to_abaqus_input,
    fem_packet_to_ansys_input,
    generate_report,
    propagate_over_layout,
)

app = typer.Typer(
    name="road",
    help="Audio-to-Musical-Road Engineering System",
)

P = ParamSpec("P")
R = TypeVar("R")


def _run_command(func: Callable[P, R]) -> Callable[P, R]:
    """Decorator to wrap CLI commands with standardized error handling."""

    def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
        try:
            return func(*args, **kwargs)
        except typer.Exit:
            raise
        except Exception as e:
            exit_code = print_error(e, verbose=False)
            raise typer.Exit(code=exit_code) from None

    return wrapper


@app.callback()
def main() -> None:
    """Audio-to-Musical-Road Engineering System."""
    pass


@_run_command
@app.command(name="version")
def version_cmd() -> None:
    """Print version and safety banner."""
    typer.echo(f"audio-musical-road {__version__}")
    typer.echo(get_safety_banner())


@_run_command
@app.command(name="doctor")
def doctor_cmd(
    verbose: bool = typer.Option(False, "--verbose", "-v", help="Show detailed output"),
    fix: bool = typer.Option(False, "--fix", help="Attempt to auto-fix issues (not implemented)"),
) -> None:
    """Run environment health checks.

    Checks Python version, required packages, optional packages, and project structure.

    Args:
        verbose: Show detailed output for each check.
        fix: Attempt to auto-fix issues (not implemented in v1.0.0).
    """
    import sys

    checks_passed = 0
    checks_failed = 0
    checks_warned = 0

    def check(
        name: str,
        condition: bool,
        message: str = "",
        remedy: str = "",
        warning: bool = False,
    ) -> None:
        nonlocal checks_passed, checks_failed, checks_warned
        if condition:
            if verbose:
                typer.echo(f"  [PASS] {name}")
            checks_passed += 1
        else:
            if warning:
                typer.echo(f"  [WARN] {name}: {message}", err=True)
                if remedy:
                    typer.echo(f"         Remedy: {remedy}", err=True)
                checks_warned += 1
            else:
                typer.echo(f"  [FAIL] {name}: {message}", err=True)
                if remedy:
                    typer.echo(f"         Remedy: {remedy}", err=True)
                checks_failed += 1

    # Python version check
    py_version = sys.version_info
    check(
        "Python version >= 3.11",
        py_version >= (3, 11),
        f"Found Python {py_version.major}.{py_version.minor}.{py_version.micro}",
        "Upgrade to Python 3.11 or later",
    )

    # Required packages
    required_packages = [
        ("numpy", "numpy"),
        ("scipy", "scipy"),
        ("librosa", "librosa"),
        ("pydantic", "pydantic"),
        ("matplotlib", "matplotlib"),
        ("svgwrite", "svgwrite"),
        ("typer", "typer"),
        ("ruff", "ruff"),
        ("basedpyright", "basedpyright"),
    ]

    for display_name, import_name in required_packages:
        try:
            mod = __import__(import_name)
            ver = getattr(mod, "__version__", "unknown")
            check(f"Required: {display_name}", True, f"v{ver}")
        except ImportError:
            check(
                f"Required: {display_name}",
                False,
                "Not installed",
                f"Install with: uv add {import_name}",
            )

    # Optional packages
    optional_packages = [
        ("pYIN (librosa)", "librosa"),
        ("pytest", "pytest"),
        ("hypothesis", "hypothesis"),
        ("pip-audit", "pip_audit"),
    ]

    for display_name, import_name in optional_packages:
        try:
            mod = __import__(import_name)
            ver = getattr(mod, "__version__", "unknown")
            check(f"Optional: {display_name}", True, f"v{ver}", warning=True)
        except ImportError:
            check(
                f"Optional: {display_name}",
                False,
                "Not installed",
                f"Install with: uv add {import_name}",
                warning=True,
            )

    # Project structure checks
    project_root = Path.cwd()
    check(
        "pyproject.toml exists",
        (project_root / "pyproject.toml").exists(),
        "Run from project root",
        "Change to the project root directory",
    )
    check(
        "src/ directory exists",
        (project_root / "src").exists(),
        "Source directory missing",
        "Ensure you are in the project root",
    )
    check(
        "tests/ directory exists",
        (project_root / "tests").exists(),
        "Tests directory missing",
        "Ensure you are in the project root",
    )

    # Git check
    try:
        result = subprocess.run(
            ["git", "status", "--porcelain"],
            capture_output=True,
            text=True,
            timeout=5,
        )
        if result.returncode == 0:
            if result.stdout.strip():
                check(
                    "Git working tree clean",
                    False,
                    f"Uncommitted changes: {result.stdout.strip()[:100]}",
                    "Commit or stash changes before release",
                    warning=True,
                )
            else:
                check("Git working tree clean", True)
        else:
            check(
                "Git repository",
                False,
                "Not a git repo or git not available",
                "Initialize git repository",
                warning=True,
            )
    except (subprocess.SubprocessError, FileNotFoundError):
        check(
            "Git available",
            False,
            "git command not found",
            "Install git",
            warning=True,
        )

    # Summary
    typer.echo("")
    typer.echo(f"Results: {checks_passed} passed, {checks_warned} warnings, {checks_failed} failed")

    if checks_failed > 0:
        raise DoctorError(
            "environment",
            f"{checks_failed} environment check(s) failed",
            "Fix the failed checks above. Run with --verbose for details.",
        )

    typer.echo("")
    typer.echo(get_safety_banner())


melody_app = typer.Typer(name="melody", help="Melody validation and inspection")
app.add_typer(melody_app)


@_run_command
@melody_app.command(name="validate")
def melody_validate(path: str) -> None:
    """Validate a melody file (CSV or JSON) and print a summary.

    Args:
        path: Path to melody file (.csv or .json).
    """
    from pathlib import Path

    melody_path = Path(path)
    melody = read_melody(melody_path)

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


@_run_command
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
    melody = read_melody(Path(melody_path))

    # Convert to SI
    speed_m_s = kmh_to_m_s(speed_kmh)
    groove_width_m = mm_to_m(width_mm)
    depth_m = mm_to_m(depth_mm)

    # Compile layout - exceptions handled by decorator
    layout = compile_layout(
        melody=melody,
        speed_m_s=speed_m_s,
        groove_width_m=groove_width_m,
        depth_m=depth_m,
        calibration_factor=calibration_factor,
    )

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
        raise typer.Exit(code=1)

    # Handle warnings
    for warning in report.warnings:
        typer.echo(f"WARN  {warning.rule_name}: {warning.message}", err=True)

    # Write chainage.csv
    output_dir = Path(out)
    output_dir.mkdir(parents=True, exist_ok=True)
    chainage_path = output_dir / "chainage.csv"

    hash_val = write_chainage_csv(layout, chainage_path, overwrite=force)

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

        # Write project.json
        project_json_path = project_out_dir / "project.json"
        save_project(project, project_json_path)

        # Render SVG if requested
        if svg is not None:
            svg_path = Path(svg)
            svg_hash = render_svg(layout, project, svg_path, overwrite=force)
            typer.echo(f"SVG rendered: {svg_path} (sha256: {svg_hash})")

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


@_run_command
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
    melody = read_melody(Path(melody_path))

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

    # Run optimizer - exceptions handled by decorator
    result = optimize(melody, params, max_iterations=100)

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
        assert result.layout is not None
        hash_val = write_chainage_csv(result.layout, chainage_path, overwrite=force)

        # Write transformations.json
        trans_path = output_dir / "transformations.json"
        trans_path.write_text(json.dumps(result.log.to_dict(), indent=2), encoding="utf-8")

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


@_run_command
@app.command(name="export")
def export_cmd(
    project_path: str,
    out: str = typer.Option(..., "--out", help="Output directory for layout.svg"),
    force: bool = typer.Option(False, "--force", help="Overwrite existing layout.svg"),
    format: str = typer.Option("svg", "--format", help="Output format: svg or dxf"),
    acknowledgment: str | None = typer.Option(
        None, "--acknowledgment", help="Path to reviewer acknowledgment JSON (required for DXF)"
    ),
) -> None:
    """Export layout from a project.json file.

    Args:
        project_path: Path to project.json.
        out: Output directory.
        force: Overwrite existing file if present.
        format: Output format: "svg" or "dxf" (default: svg).
        acknowledgment: Path to reviewer acknowledgment JSON.
            Required when --format dxf.
    """
    from pathlib import Path

    from audio_musical_road.project.acknowledgment import (
        read_acknowledgment,
        verify_acknowledgment,
    )

    project_file = Path(project_path)
    if not project_file.exists():
        typer.echo(f"Project file not found: {project_file}", err=True)
        raise typer.Exit(code=1)

    # Load project - exceptions handled by decorator
    project = load_project(project_file)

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

    melody = read_melody(source_path)

    # Recompile layout from project parameters
    from audio_musical_road.physics.calibration import CalibrationParameters

    calibration = CalibrationParameters(
        factor=project.calibration.factor,
        source=project.calibration.source,
        notes=project.calibration.notes,
    )

    layout = compile_layout(
        melody=melody,
        speed_m_s=project.design_parameters.target_speed_m_s,
        groove_width_m=project.design_parameters.groove_width_m,
        depth_m=project.design_parameters.groove_depth_m,
        calibration_factor=calibration.factor,
    )

    # ---- Format-specific behavior ----
    if format == "svg":
        # Current behavior unchanged
        output_dir = Path(out)
        output_dir.mkdir(parents=True, exist_ok=True)
        svg_path = output_dir / "layout.svg"

        svg_hash = render_svg(layout, project, svg_path, overwrite=force)

        typer.echo(f"exported {svg_path} (sha256 {svg_hash})")
        typer.echo("\n" + get_safety_banner())
        return

    if format == "dxf":
        # DXF requires acknowledgment
        if acknowledgment is None:
            typer.echo(
                "ERROR  ConfirmationRequiredError",
                err=True,
            )
            typer.echo(
                "DXF export requires --acknowledgment <path>.",
                err=True,
            )
            typer.echo(
                "Remedy: read docs/dxf-export.md, create an acknowledgment record, and rerun.",
                err=True,
            )
            raise typer.Exit(code=1)

        # Read and validate the acknowledgment record
        try:
            ack_path = Path(acknowledgment)
            if not ack_path.exists():
                typer.echo(
                    f"Acknowledgment file not found: {ack_path}",
                    err=True,
                )
                raise typer.Exit(code=1)
            ack = read_acknowledgment(ack_path)
        except ConfirmationRequiredError as exc:
            typer.echo(
                "ERROR  ConfirmationRequiredError",
                err=True,
            )
            typer.echo(
                f"DXF export failed: {exc}",
                err=True,
            )
            raise typer.Exit(code=1) from None

        # Verify the acknowledgment matches the project
        try:
            verify_acknowledgment(ack, project)
        except ConfirmationRequiredError as exc:
            typer.echo(
                "ERROR  ConfirmationRequiredError",
                err=True,
            )
            typer.echo(
                f"DXF export failed: {exc}",
                err=True,
            )
            raise typer.Exit(code=1) from None

        # Call reproduce() with strict=True before DXF export.
        # This is a precondition: the CLI does this.

        reproduce_result = reproduce(project_file, strict=True)
        if not reproduce_result.matched:
            typer.echo(
                "ERROR  ReproducibilityError",
                err=True,
            )
            typer.echo(
                f"DXF export failed: project reproduce did not match.\n"
                f"Details: {reproduce_result.details}",
                err=True,
            )
            raise typer.Exit(code=1)

        # Write the DXF
        output_dir = Path(out)
        output_dir.mkdir(parents=True, exist_ok=True)
        dxf_path = output_dir / "layout.dxf"

        try:
            dxf_hash = write_dxf(
                project=project,
                layout=layout,
                acknowledgment=ack,
                path=dxf_path,
                overwrite=force,
            )
        except MusicalRoadError as exc:
            typer.echo(
                "ERROR  DXF export failed",
                err=True,
            )
            typer.echo(f"{exc}", err=True)
            raise typer.Exit(code=1) from None

        # Print success message and reviewer info to stderr for auditable shell history
        typer.echo(f"exported {dxf_path} (sha256 {dxf_hash})")
        typer.echo(
            f"reviewer: {ack.reviewer_name} ({ack.reviewer_role})",
            err=True,
        )
        typer.echo("\n" + get_safety_banner())
        return

    # Unknown format
    typer.echo(
        f"ERROR: Unknown format '{format}'. Use 'svg' or 'dxf'.",
        err=True,
    )
    raise typer.Exit(code=1)


@_run_command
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

    # Reproduce - exceptions handled by decorator
    result = reproduce(project_file, strict=True)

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


validation_app = typer.Typer(name="validation", help="Validation analyses")
app.add_typer(validation_app)


@_run_command
@validation_app.command(name="sensitivity")
def validation_sensitivity(
    project_path: str = typer.Argument(..., help="Path to project.json"),
    delta_fraction: float = typer.Option(0.10, "--delta", help="Fractional sweep range (±delta)"),
    n_points: int = typer.Option(11, "--points", help="Number of sweep points"),
) -> None:
    """Run one-at-a-time sensitivity sweeps for all segments.

    Args:
        project_path: Path to project.json.
        delta_fraction: Fractional sweep range (default 0.10 = ±10%).
        n_points: Number of points per sweep (default 11).
    """
    from pathlib import Path

    project_file = Path(project_path)
    if not project_file.exists():
        typer.echo(f"Project file not found: {project_file}", err=True)
        raise typer.Exit(code=1)

    project = load_project(project_file)

    # Reconstruct melody from source
    project_dir = project_file.parent
    source_path = project_dir / project.source.source_path
    if not source_path.exists():
        typer.echo(f"Source melody not found: {source_path}", err=True)
        raise typer.Exit(code=1)

    melody = read_melody(source_path)

    # Recompile layout from project parameters
    from audio_musical_road.physics.calibration import CalibrationParameters

    calibration = CalibrationParameters(
        factor=project.calibration.factor,
        source=project.calibration.source,
        notes=project.calibration.notes,
    )

    layout = compile_layout(
        melody=melody,
        speed_m_s=project.design_parameters.target_speed_m_s,
        groove_width_m=project.design_parameters.groove_width_m,
        depth_m=project.design_parameters.groove_depth_m,
        calibration_factor=calibration.factor,
    )

    # Run sensitivity analysis for each segment
    from audio_musical_road.validation import (
        compute_rankings,
        interpret_sweep,
        sweep_depth,
        sweep_spacing,
        sweep_speed,
        sweep_width,
    )

    typer.echo("Sensitivity Analysis")
    typer.echo("=" * 60)

    for _i, segment in enumerate(layout.segments):
        typer.echo(
            f"\nSegment {segment.segment_id} (note: {segment.event.id}, "
            f"f={segment.event.pitch_hz:.2f} Hz)"
        )

        sweeps = (
            sweep_speed(
                base_speed_m_s=layout.speed_m_s,
                base_spacing_m=segment.spacing_m,
                base_width_m=layout.groove_width_m,
                base_calibration=layout.calibration_factor,
                delta_fraction=delta_fraction,
                n_points=n_points,
            ),
            sweep_width(
                base_speed_m_s=layout.speed_m_s,
                base_spacing_m=segment.spacing_m,
                base_width_m=layout.groove_width_m,
                base_calibration=layout.calibration_factor,
                delta_fraction=delta_fraction,
                n_points=n_points,
            ),
            sweep_spacing(
                base_speed_m_s=layout.speed_m_s,
                base_spacing_m=segment.spacing_m,
                base_width_m=layout.groove_width_m,
                base_calibration=layout.calibration_factor,
                delta_fraction=delta_fraction,
                n_points=n_points,
            ),
            sweep_depth(
                base_speed_m_s=layout.speed_m_s,
                base_spacing_m=segment.spacing_m,
                base_width_m=layout.groove_width_m,
                base_calibration=layout.calibration_factor,
                n_points=n_points,
            ),
        )

        rankings = compute_rankings(sweeps)

        typer.echo("  Rankings (fractional frequency change over sweep range):")
        for param, metric in rankings:
            typer.echo(f"    {param:8s}: {metric * 100:6.2f}%")

        typer.echo("  Interpretations:")
        for sweep in sweeps:
            typer.echo(f"    {interpret_sweep(sweep)}")

    typer.echo("\n" + get_safety_banner())


@_run_command
@validation_app.command(name="uncertainty")
def validation_uncertainty(
    project_path: str = typer.Argument(..., help="Path to project.json"),
    sigma_speed_kmh: float = typer.Option(
        1.0, "--sigma-speed-kmh", help="Speed uncertainty in km/h"
    ),
    sigma_width_mm: float = typer.Option(0.1, "--sigma-width-mm", help="Width uncertainty in mm"),
    sigma_depth_mm: float = typer.Option(0.1, "--sigma-depth-mm", help="Depth uncertainty in mm"),
    sigma_spacing_mm: float = typer.Option(
        0.1, "--sigma-spacing-mm", help="Spacing uncertainty in mm"
    ),
) -> None:
    """Run first-order uncertainty propagation for all segments.

    Args:
        project_path: Path to project.json.
        sigma_speed_kmh: Speed standard uncertainty in km/h.
        sigma_width_mm: Width standard uncertainty in mm.
        sigma_depth_mm: Depth standard uncertainty in mm.
        sigma_spacing_mm: Spacing standard uncertainty in mm.
    """
    from pathlib import Path

    from audio_musical_road.physics.units import kmh_to_m_s, mm_to_m

    project_file = Path(project_path)
    if not project_file.exists():
        typer.echo(f"Project file not found: {project_file}", err=True)
        raise typer.Exit(code=1)

    project = load_project(project_file)

    # Reconstruct melody from source
    project_dir = project_file.parent
    source_path = project_dir / project.source.source_path
    if not source_path.exists():
        typer.echo(f"Source melody not found: {source_path}", err=True)
        raise typer.Exit(code=1)

    melody = read_melody(source_path)

    # Recompile layout
    from audio_musical_road.physics.calibration import CalibrationParameters

    calibration = CalibrationParameters(
        factor=project.calibration.factor,
        source=project.calibration.source,
        notes=project.calibration.notes,
    )

    layout = compile_layout(
        melody=melody,
        speed_m_s=project.design_parameters.target_speed_m_s,
        groove_width_m=project.design_parameters.groove_width_m,
        depth_m=project.design_parameters.groove_depth_m,
        calibration_factor=calibration.factor,
    )

    # Convert sigmas to SI
    sigma_speed_m_s = kmh_to_m_s(sigma_speed_kmh)
    sigma_width_m = mm_to_m(sigma_width_mm)
    sigma_depth_m = mm_to_m(sigma_depth_mm)
    sigma_spacing_m = mm_to_m(sigma_spacing_mm)

    # Run uncertainty propagation
    results = propagate_over_layout(
        layout=layout,
        sigma_speed_m_s=sigma_speed_m_s,
        sigma_width_m=sigma_width_m,
        sigma_depth_m=sigma_depth_m,
        sigma_spacing_m=sigma_spacing_m,
    )

    typer.echo("Uncertainty Propagation (First-Order)")
    typer.echo("=" * 60)
    typer.echo(
        f"Input sigmas: v={sigma_speed_kmh:.2f} km/h, "
        f"w={sigma_width_mm:.2f} mm, d={sigma_depth_mm:.2f} mm, s={sigma_spacing_mm:.2f} mm"
    )
    typer.echo("")

    for _i, (segment, result) in enumerate(zip(layout.segments, results, strict=False)):
        typer.echo(f"Segment {segment.segment_id} (note: {segment.event.id})")
        typer.echo(f"  Nominal f:     {result.nominal_frequency_hz:.3f} Hz")
        typer.echo(f"  sigma_f:       {result.sigma_frequency_hz:.3f} Hz")
        typer.echo(f"  Rel. sigma:    {result.relative_sigma * 100:.2f}%")
        typer.echo(f"  Bounds:        [{result.lower_hz:.3f}, {result.upper_hz:.3f}] Hz")
        typer.echo("  Contributions:")
        for src, frac in result.contributions.items():
            typer.echo(f"    {src:12s}: {frac * 100:5.1f}%")
        typer.echo("")

    typer.echo("Assumptions:")
    for a in results[0].assumptions:
        typer.echo(f"  - {a}")

    typer.echo("\n" + get_safety_banner())


@_run_command
@validation_app.command(name="benchmark")
def validation_benchmark(
    project_path: str = typer.Argument(..., help="Path to project.json"),
    tol_multiplier: float = typer.Option(
        1.0, "--tol-multiplier", help="Tolerance multiplier for benchmarks"
    ),
) -> None:
    """Compare layout frequencies against published benchmarks.

    Args:
        project_path: Path to project.json.
        tol_multiplier: Multiply benchmark tolerances by this factor.
    """
    from pathlib import Path

    project_file = Path(project_path)
    if not project_file.exists():
        typer.echo(f"Project file not found: {project_file}", err=True)
        raise typer.Exit(code=1)

    project = load_project(project_file)

    # Reconstruct melody from source
    project_dir = project_file.parent
    source_path = project_dir / project.source.source_path
    if not source_path.exists():
        typer.echo(f"Source melody not found: {source_path}", err=True)
        raise typer.Exit(code=1)

    melody = read_melody(source_path)

    # Recompile layout
    from audio_musical_road.physics.calibration import CalibrationParameters

    calibration = CalibrationParameters(
        factor=project.calibration.factor,
        source=project.calibration.source,
        notes=project.calibration.notes,
    )

    layout = compile_layout(
        melody=melody,
        speed_m_s=project.design_parameters.target_speed_m_s,
        groove_width_m=project.design_parameters.groove_width_m,
        depth_m=project.design_parameters.groove_depth_m,
        calibration_factor=calibration.factor,
    )

    # Run benchmark comparison
    results = compare_layout_to_benchmarks(layout, tol_multiplier=tol_multiplier)

    typer.echo("Benchmark Comparison")
    typer.echo("=" * 60)

    if not results:
        typer.echo("No benchmarks matched (speed not within 20% of any reference).")
    else:
        for r in results:
            status = "WITHIN" if r.within_tolerance else "OUTSIDE"
            typer.echo(f"  {r.benchmark.name}")
            typer.echo(f"    Expected: {r.benchmark.expected_frequency_hz:.2f} Hz")
            typer.echo(f"    Predicted: {r.predicted_frequency_hz:.2f} Hz")
            typer.echo(f"    Delta: {r.delta_hz:+.2f} Hz")
            typer.echo(f"    Tolerance: ±{r.benchmark.tolerance_hz * tol_multiplier:.1f} Hz")
            typer.echo(f"    Status: {status}")
            typer.echo(f"    Source: {r.benchmark.source}")
            typer.echo("")

    typer.echo(get_safety_banner())


@_run_command
@validation_app.command(name="fem-export")
def validation_fem_export(
    project_path: str = typer.Argument(..., help="Path to project.json"),
    out: str = typer.Option(..., "--out", help="Output directory for FEM files"),
    format: str = typer.Option("abaqus", "--format", help="Export format: abaqus, ansys, or json"),
    force: bool = typer.Option(False, "--force", help="Overwrite existing files"),
) -> None:
    """Export FEM input packets for all segments.

    Args:
        project_path: Path to project.json.
        out: Output directory.
        format: Export format (abaqus, ansys, json).
        force: Overwrite existing files.
    """
    import json
    from pathlib import Path

    project_file = Path(project_path)
    if not project_file.exists():
        typer.echo(f"Project file not found: {project_file}", err=True)
        raise typer.Exit(code=1)

    project = load_project(project_file)

    # Reconstruct melody from source
    project_dir = project_file.parent
    source_path = project_dir / project.source.source_path
    if not source_path.exists():
        typer.echo(f"Source melody not found: {source_path}", err=True)
        raise typer.Exit(code=1)

    melody = read_melody(source_path)

    # Recompile layout
    from audio_musical_road.physics.calibration import CalibrationParameters

    calibration = CalibrationParameters(
        factor=project.calibration.factor,
        source=project.calibration.source,
        notes=project.calibration.notes,
    )

    layout = compile_layout(
        melody=melody,
        speed_m_s=project.design_parameters.target_speed_m_s,
        groove_width_m=project.design_parameters.groove_width_m,
        depth_m=project.design_parameters.groove_depth_m,
        calibration_factor=calibration.factor,
    )

    # Create FEM packets
    packets = create_fem_packets_from_layout(layout)

    output_dir = Path(out)
    output_dir.mkdir(parents=True, exist_ok=True)

    # Export based on format
    if format == "abaqus":
        for packet in packets:
            content = fem_packet_to_abaqus_input(packet)
            out_file = output_dir / f"{packet.segment_id}.inp"
            if out_file.exists() and not force:
                typer.echo(f"File exists: {out_file} (use --force to overwrite)", err=True)
                raise typer.Exit(code=1)
            out_file.write_text(content, encoding="utf-8")
            typer.echo(f"Written: {out_file}")
    elif format == "ansys":
        for packet in packets:
            content = fem_packet_to_ansys_input(packet)
            out_file = output_dir / f"{packet.segment_id}.inp"
            if out_file.exists() and not force:
                typer.echo(f"File exists: {out_file} (use --force to overwrite)", err=True)
                raise typer.Exit(code=1)
            out_file.write_text(content, encoding="utf-8")
            typer.echo(f"Written: {out_file}")
    elif format == "json":
        # Export all packets as JSON
        packets_data: list[dict[str, object]] = []
        for packet in packets:
            packets_data.append(
                {
                    "segment_id": packet.segment_id,
                    "chainage_start_m": packet.chainage_start_m,
                    "chainage_end_m": packet.chainage_end_m,
                    "groove_width_m": packet.groove_width_m,
                    "groove_depth_m": packet.groove_depth_m,
                    "groove_spacing_m": packet.groove_spacing_m,
                    "num_grooves": packet.num_grooves,
                    "material": {
                        "name": packet.material.name,
                        "youngs_modulus_pa": packet.material.youngs_modulus_pa,
                        "poissons_ratio": packet.material.poissons_ratio,
                        "density_kg_m3": packet.material.density_kg_m3,
                    },
                    "speed_m_s": packet.speed_m_s,
                    "calibration_factor": packet.calibration_factor,
                    "assumptions": list(packet.assumptions),
                }
            )
        out_file = output_dir / "fem_packets.json"
        if out_file.exists() and not force:
            typer.echo(f"File exists: {out_file} (use --force to overwrite)", err=True)
            raise typer.Exit(code=1)
        out_file.write_text(json.dumps(packets_data, indent=2), encoding="utf-8")
        typer.echo(f"Written: {out_file}")
    else:
        typer.echo(f"Unknown format: {format}. Use abaqus, ansys, or json.", err=True)
        raise typer.Exit(code=1)

    typer.echo(f"\nExported {len(packets)} FEM packet(s) to {output_dir}")
    typer.echo("\n" + get_safety_banner())


@_run_command
@validation_app.command(name="report")
def validation_report(
    project_path: str = typer.Argument(..., help="Path to project.json"),
    out: str = typer.Option(..., "--out", help="Output directory for report.md"),
    force: bool = typer.Option(False, "--force", help="Overwrite existing report.md"),
    sigma_speed_kmh: float = typer.Option(
        1.0, "--sigma-speed-kmh", help="Speed uncertainty in km/h"
    ),
    sigma_width_mm: float = typer.Option(0.1, "--sigma-width-mm", help="Width uncertainty in mm"),
    sigma_depth_mm: float = typer.Option(0.1, "--sigma-depth-mm", help="Depth uncertainty in mm"),
    sigma_spacing_mm: float = typer.Option(
        0.1, "--sigma-spacing-mm", help="Spacing uncertainty in mm"
    ),
    tol_multiplier: float = typer.Option(
        1.0, "--tol-multiplier", help="Benchmark tolerance multiplier"
    ),
) -> None:
    """Generate a complete validation report (Markdown).

    Args:
        project_path: Path to project.json.
        out: Output directory.
        force: Overwrite existing report.md.
        sigma_speed_kmh: Speed uncertainty in km/h.
        sigma_width_mm: Width uncertainty in mm.
        sigma_depth_mm: Depth uncertainty in mm.
        sigma_spacing_mm: Spacing uncertainty in mm.
        tol_multiplier: Benchmark tolerance multiplier.
    """
    from pathlib import Path

    from audio_musical_road.physics.units import kmh_to_m_s, mm_to_m
    from audio_musical_road.validation import (
        compute_rankings,
        interpret_sweep,
        sweep_depth,
        sweep_spacing,
        sweep_speed,
        sweep_width,
    )

    project_file = Path(project_path)
    if not project_file.exists():
        typer.echo(f"Project file not found: {project_file}", err=True)
        raise typer.Exit(code=1)

    project = load_project(project_file)

    # Reconstruct melody from source
    project_dir = project_file.parent
    source_path = project_dir / project.source.source_path
    if not source_path.exists():
        typer.echo(f"Source melody not found: {source_path}", err=True)
        raise typer.Exit(code=1)

    melody = read_melody(source_path)

    # Recompile layout
    from audio_musical_road.physics.calibration import CalibrationParameters

    calibration = CalibrationParameters(
        factor=project.calibration.factor,
        source=project.calibration.source,
        notes=project.calibration.notes,
    )

    layout = compile_layout(
        melody=melody,
        speed_m_s=project.design_parameters.target_speed_m_s,
        groove_width_m=project.design_parameters.groove_width_m,
        depth_m=project.design_parameters.groove_depth_m,
        calibration_factor=calibration.factor,
    )

    # Run sensitivity analysis
    sensitivity_results: list[SensitivityResult] = []
    for segment in layout.segments:
        sweeps = (
            sweep_speed(
                base_speed_m_s=layout.speed_m_s,
                base_spacing_m=segment.spacing_m,
                base_width_m=layout.groove_width_m,
                base_calibration=layout.calibration_factor,
                delta_fraction=0.10,
                n_points=11,
            ),
            sweep_width(
                base_speed_m_s=layout.speed_m_s,
                base_spacing_m=segment.spacing_m,
                base_width_m=layout.groove_width_m,
                base_calibration=layout.calibration_factor,
                delta_fraction=0.10,
                n_points=11,
            ),
            sweep_spacing(
                base_speed_m_s=layout.speed_m_s,
                base_spacing_m=segment.spacing_m,
                base_width_m=layout.groove_width_m,
                base_calibration=layout.calibration_factor,
                delta_fraction=0.10,
                n_points=11,
            ),
            sweep_depth(
                base_speed_m_s=layout.speed_m_s,
                base_spacing_m=segment.spacing_m,
                base_width_m=layout.groove_width_m,
                base_calibration=layout.calibration_factor,
                n_points=11,
            ),
        )
        rankings = compute_rankings(sweeps)
        interpretations = {s.parameter: interpret_sweep(s) for s in sweeps}
        analytical = compute_analytical_sensitivity(
            speed_m_s=layout.speed_m_s,
            spacing_m=segment.spacing_m,
            width_m=layout.groove_width_m,
            calibration_factor=layout.calibration_factor,
        )
        sensitivity_results.append(
            SensitivityResult(
                sweeps=sweeps,
                rankings=rankings,
                interpretations=interpretations,
                analytical=analytical,
            )
        )

    # Run uncertainty propagation
    sigma_speed_m_s = kmh_to_m_s(sigma_speed_kmh)
    sigma_width_m = mm_to_m(sigma_width_mm)
    sigma_depth_m = mm_to_m(sigma_depth_mm)
    sigma_spacing_m = mm_to_m(sigma_spacing_mm)

    uncertainty_results = propagate_over_layout(
        layout=layout,
        sigma_speed_m_s=sigma_speed_m_s,
        sigma_width_m=sigma_width_m,
        sigma_depth_m=sigma_depth_m,
        sigma_spacing_m=sigma_spacing_m,
    )

    # Run benchmark comparison
    benchmark_results = compare_layout_to_benchmarks(layout, tol_multiplier=tol_multiplier)

    # Create FEM packets
    fem_packets = create_fem_packets_from_layout(layout)

    # Generate report
    generated_utc = datetime.now(UTC).isoformat().replace("+00:00", "Z")
    # Use source path as project name since ProjectFile doesn't have project_name
    project_name = Path(project.source.source_path).stem
    report = generate_report(
        project_name=project_name,
        layout_id=project.project_hash[:12],
        layout=layout,
        sensitivity_results=sensitivity_results,
        uncertainty_results=uncertainty_results,
        benchmark_results=benchmark_results,
        fem_packets=fem_packets,
        generated_utc=generated_utc,
    )

    # Save report
    output_dir = Path(out)
    output_dir.mkdir(parents=True, exist_ok=True)
    report_path = output_dir / "validation_report.md"

    if report_path.exists() and not force:
        typer.echo(f"File exists: {report_path} (use --force to overwrite)", err=True)
        raise typer.Exit(code=1)

    report_path.write_text(report, encoding="utf-8")
    typer.echo(f"Report written: {report_path}")
    typer.echo("\n" + get_safety_banner())
