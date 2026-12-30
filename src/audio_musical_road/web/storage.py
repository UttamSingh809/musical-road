"""Ephemeral run-directory storage with strict id and path containment.

Run directories live under ``ROAD_WEB_RUN_DIR`` (default: the system temp
directory). No run artifact is ever written into the repository working
tree, ``data/``, or ``examples/``.
"""

from __future__ import annotations

import os
import re
import secrets
import tempfile
from pathlib import Path

RUN_ID_PATTERN = re.compile(r"^[a-f0-9]{16}$")
DEFAULT_RUN_DIRNAME = "audio_musical_road_runs"

# Expected run outputs only. The uploaded source audio is intentionally not
# downloadable through the artifact endpoint.
ARTIFACT_ALLOWLIST = frozenset(
    {
        "project.json",
        "preview.svg",
        "grooves.csv",
        "proposal.dxf",
        "acknowledgment.json",
        "candidate_melody.json",
        "confirmed_melody.json",
        "confirmation.json",
        "inspection.json",
        "manual_melody.json",
    }
)

# Compiled artifacts live under <run>/compiled; provenance files live at the
# run root. The audio source is intentionally not downloadable.
COMPILED_ARTIFACTS = frozenset(
    {
        "project.json",
        "preview.svg",
        "grooves.csv",
        "proposal.dxf",
        "acknowledgment.json",
    }
)


def run_root() -> Path:
    """Return the resolved, created run root.

    Reads ``ROAD_WEB_RUN_DIR`` on every call so tests can monkeypatch it.
    """
    configured = os.environ.get("ROAD_WEB_RUN_DIR")
    root = (
        Path(configured).expanduser()
        if configured
        else Path(tempfile.gettempdir()) / DEFAULT_RUN_DIRNAME
    )
    resolved = root.resolve()
    resolved.mkdir(parents=True, exist_ok=True)
    return resolved


def create_run() -> tuple[Path, str]:
    """Create an isolated run directory and return its path and id."""
    root = run_root()
    for _ in range(16):
        run_id = secrets.token_hex(8)
        candidate = root / run_id
        try:
            candidate.mkdir()
        except FileExistsError:
            continue
        return candidate, run_id
    raise RuntimeError("could not allocate a unique web run directory")


def resolve_run(run_id: str) -> Path:
    """Validate ``run_id`` and return the contained run directory.

    Raises:
        ValueError: If the id fails the strict pattern or resolves outside
            the run root (traversal defense in depth).
        FileNotFoundError: If the directory does not exist.
    """
    if RUN_ID_PATTERN.fullmatch(run_id) is None:
        raise ValueError(f"invalid run_id {run_id!r}: expected 16 lowercase hexadecimal characters")
    root = run_root()
    run_dir = (root / run_id).resolve()
    if run_dir.parent != root or run_dir.name != run_id:
        raise ValueError(f"run_id {run_id!r} escapes the run root")
    if not run_dir.is_dir():
        raise FileNotFoundError(f"run {run_id!r} not found")
    return run_dir


def resolve_artifact(run_id: str, filename: str) -> Path:
    """Return a validated artifact path inside the run directory.

    Raises:
        ValueError: If the run id is invalid.
        FileNotFoundError: If the run does not exist, the filename is not
            allowlisted, or the artifact is not a file inside its directory.
    """
    run_dir = resolve_run(run_id)
    if filename not in ARTIFACT_ALLOWLIST:
        raise FileNotFoundError(f"artifact {filename!r} is not available")
    base = (run_dir / "compiled") if filename in COMPILED_ARTIFACTS else run_dir
    base_resolved = base.resolve()
    candidate = (base_resolved / filename).resolve()
    if candidate.parent != base_resolved or not candidate.is_file():
        raise FileNotFoundError(f"artifact {filename!r} not found")
    return candidate
