from __future__ import annotations

import typer

from audio_musical_road import __version__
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
