from __future__ import annotations

import hashlib
import subprocess
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[2]
REFERENCE_MELODY = PROJECT_ROOT / "examples" / "reference_melody.csv"
REFERENCE_PROJECT = PROJECT_ROOT / "examples" / "reference_project" / "project.json"
REFERENCE_CHAINAGE_HASH = PROJECT_ROOT / "tests" / "fixtures" / "reference_chainage.sha256"


def _run_road(args: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["uv", "run", "road", *args],
        capture_output=True,
        check=False,
        cwd=PROJECT_ROOT,
        text=True,
    )


def _compile_reference(output_dir: Path) -> subprocess.CompletedProcess[str]:
    return _run_road(
        [
            "compile",
            str(REFERENCE_MELODY),
            "--speed-kmh",
            "60",
            "--width-mm",
            "24",
            "--depth-mm",
            "4",
            "--out",
            str(output_dir),
            "--force",
        ]
    )


@pytest.mark.reference
def test_reference_melody_compiles_at_60kmh(tmp_path: Path) -> None:
    result = _compile_reference(tmp_path / "compiled")

    assert result.returncode == 0, f"{result.stdout}\n{result.stderr}"
    assert "0 hard" in result.stdout
    assert "HARD  " not in result.stderr


@pytest.mark.reference
def test_reference_melody_produces_expected_chainage_hash(tmp_path: Path) -> None:
    result = _compile_reference(tmp_path / "compiled")

    assert result.returncode == 0, f"{result.stdout}\n{result.stderr}"
    chainage_path = tmp_path / "compiled" / "chainage.csv"
    actual_hash = hashlib.sha256(chainage_path.read_bytes()).hexdigest()
    expected_hash = REFERENCE_CHAINAGE_HASH.read_text(encoding="utf-8").strip()

    assert actual_hash == expected_hash


@pytest.mark.reference
def test_reference_project_reproduces() -> None:
    result = _run_road(["reproduce", str(REFERENCE_PROJECT)])

    assert result.returncode == 0, f"{result.stdout}\n{result.stderr}"
    assert "reproduced exactly" in result.stdout


@pytest.mark.reference
def test_reference_melody_file_is_byte_stable() -> None:
    melody_hash = hashlib.sha256(REFERENCE_MELODY.read_bytes()).hexdigest()

    assert melody_hash == "1abad09c15c473d449ed0e6a6e7cf9f2c13f61bb7df8196c2529cb1b133a293e"
