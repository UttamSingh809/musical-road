from __future__ import annotations

import typer

from audio_musical_road import __version__
from audio_musical_road.errors import InfeasibleFrequencyError, NoteTooShortError
from audio_musical_road.export.chainage_csv import write_chainage_csv
from audio_musical_road.geometry.layout import compile_layout
from audio_musical_road.melody.ingest import read_melody
from audio_musical_road.physics.calibration import DEFAULT_CALIBRATION_FACTOR
from audio_musical_road.physics.units import kmh_to_m_s, mm_to_m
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
) -> None:
    """Compile a melody into a road groove layout and write chainage.csv.

    Args:
        melody_path: Path to melody file (.csv or .json).
        speed_kmh: Vehicle speed in km/h.
        width_mm: Groove width in mm.
        depth_mm: Groove depth in mm.
        calibration_factor: Dimensionless calibration factor k (default 1.0).
        out: Output directory.
        force: Overwrite existing chainage.csv if present.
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
        # The error message doesn't include note_id, but we can try to identify it
        typer.echo(f"InfeasibleFrequencyError: {e}", err=True)
        raise typer.Exit(code=1) from None
    except Exception as e:
        typer.echo(f"Compilation error: {e}", err=True)
        raise typer.Exit(code=1) from None

    # Write chainage.csv
    output_dir = Path(out)
    output_dir.mkdir(parents=True, exist_ok=True)
    chainage_path = output_dir / "chainage.csv"

    try:
        hash_val = write_chainage_csv(layout, chainage_path, overwrite=force)
    except FileExistsError:
        typer.echo(f"File exists: {chainage_path} (use --force to overwrite)", err=True)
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
    typer.echo(f"chainage sha256:     {hash_val}")
