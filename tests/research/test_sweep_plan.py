"""Tests for the sweep plan generator (research/sweep_plan.py)."""

from __future__ import annotations

import csv
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from audio_musical_road.physics.frequency import spacing_to_frequency

# Project root is the repository root (two levels up from tests/research/)
PROJECT_ROOT = Path(__file__).resolve().parent.parent


def _write_test_project(tmp_dir: str | os.PathLike, **overrides) -> str:
    """Write a minimal project.json inside tmp_dir and return its path."""
    project = {
        "schema_version": "1.0",
        "created_utc": "2026-12-11T00:00:00Z",
        "software_version": "1.1.0",
        "project_hash": "a" * 64,
        "source": {
            "kind": "manual",
            "source_path": "",
            "source_hash": "b" * 64,
            "melody_hash": "c" * 64,
        },
        "design_parameters": {
            "target_speed_m_s": 16.666666666666668,
            "groove_width_m": 0.024,
            "groove_depth_m": 0.004,
            "road_length_budget_m": None,
            "min_repetition_distance_m": 0.03,
            "speed_min_m_s": 11.11111111111111,
            "speed_max_m_s": 16.666666666666668,
            "depth_min_m": 0.003,
            "depth_max_m": 0.005,
            "width_min_m": 0.02,
            "min_note_duration_s": 0.1,
            "tight_tolerance_margin_m": 0.002,
            "large_interval_semitones": 12,
        },
        "calibration": {"factor": 1.0, "source": "default", "notes": None},
        "constraints": {"hard_failures": 0, "warnings": [], "checker_version": "1.0"},
        "transformations": {"applied": False, "entry_count": 0, "entries_hash": "d" * 64},
        "geometry_path": "chainage.csv",
        "geometry_hash": "e" * 64,
        "safety_notice": "Theoretical proposal — not a construction specification.",
    }
    # Apply design overrides
    dp = project["design_parameters"]
    for k, v in overrides.items():
        if k in dp:
            dp[k] = v
    path = os.path.join(tmp_dir, "project.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(project, f)
    return path


def _write_sweep_csv(tmp_dir: str | os.PathLike, rows: list[dict]) -> str:
    """Write a sweep CSV with the expected column layout."""
    path = os.path.join(tmp_dir, "sweep.csv")
    fieldnames = [
        "config_id",
        "target_speed_kmh",
        "spacing_mm",
        "width_mm",
        "depth_mm",
        "predicted_frequency_hz",
        "sensitivity_rank",
        "rationale",
    ]
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow(row)
    return path


def _run_sweep_plan(
    project_path: str,
    out_path: str,
    budget_configs: int = 12,
    cwd: str | None = None,
) -> subprocess.CompletedProcess:
    """Run sweep_plan.py and return the CompletedProcess."""
    # Project root is three levels up from this test file:
    # tests/research/test_sweep_plan.py -> tests/research/ -> tests/ -> project_root
    project_root = Path(__file__).resolve().parent.parent.parent
    script_path = str(project_root / "research" / "sweep_plan.py")
    args = [
        sys.executable,
        script_path,
        "--project",
        project_path,
        "--out",
        out_path,
        "--budget-configs",
        str(budget_configs),
    ]
    if cwd is None:
        cwd = str(project_root)
    return subprocess.run(args, cwd=cwd, capture_output=True, text=True)


# ── Test: contains baseline config ─────────────────────────────────────────


def test_sweep_plan_contains_baseline_config(tmp_path) -> None:
    """The sweep plan CSV always has the baseline config as row 1."""
    with tempfile.TemporaryDirectory() as tmp_dir:
        project_path = _write_test_project(tmp_dir)
        out_path = os.path.join(tmp_dir, "sweep.csv")

        result = _run_sweep_plan(project_path, out_path)
        assert result.returncode == 0, f"sweep_plan.py failed: {result.stderr}"

        with open(out_path, newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            rows = list(reader)

        assert len(rows) > 0, "Sweep plan should have at least one row"
        assert rows[0]["config_id"] == "baseline", (
            f"Row 1 should be baseline, got '{rows[0]['config_id']}'"
        )


# ── Test: varies speed by ±10% ────────────────────────────────────────────


def test_sweep_plan_varies_speed_by_plus_minus_10_percent(tmp_path) -> None:
    """Speed varies across -10%, 0, +10% of the project's target speed."""
    with tempfile.TemporaryDirectory() as tmp_dir:
        project_path = _write_test_project(
            tmp_dir,
            design_parameters={
                "target_speed_m_s": 16.666666666666668,
                "groove_width_m": 0.024,
            },
        )
        out_path = os.path.join(tmp_dir, "sweep.csv")

        result = _run_sweep_plan(project_path, out_path)
        assert result.returncode == 0, f"sweep_plan.py failed: {result.stderr}"

        with open(out_path, newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            rows = list(reader)

        speed_kmh_values = [float(r["target_speed_kmh"]) for r in rows]

        # Should have speeds at -10%, 0%, +10%
        expected_speed_kmh = 16.66666667 * 3.6
        for frac in (-0.10, 0.0, 0.10):
            expected = expected_speed_kmh * (1 + frac)
            assert abs(expected - next(s for s in speed_kmh_values if abs(s - expected) < 0.01)), (
                f"Expected speed {expected:.1f} km/h not found in {speed_kmh_values}"
            )


# ── Test: varies spacing by ±25% ─────────────────────────────────────────


def test_sweep_plan_varies_spacing_by_plus_minus_25_percent(tmp_path) -> None:
    """Spacing varies across -25%, 0, +25% of the reference spacing."""
    with tempfile.TemporaryDirectory() as tmp_dir:
        project_path = _write_test_project(
            tmp_dir,
            design_parameters={
                "target_speed_m_s": 16.666666666666668,
                "groove_width_m": 0.024,
            },
        )
        out_path = os.path.join(tmp_dir, "sweep.csv")

        result = _run_sweep_plan(project_path, out_path)
        assert result.returncode == 0, f"sweep_plan.py failed: {result.stderr}"

        with open(out_path, newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            rows = list(reader)

        spacing_mm_values = [float(r["spacing_mm"]) for r in rows]

        # Compute nominal spacing: s = k*v/f - w using C4=261.6256 Hz
        nominal_s = 1.0 * 16.66666667 / 261.6256 - 0.024
        if nominal_s <= 0:
            nominal_s = 0.02

        expected_spacings_mm = [
            nominal_s * (1 - 0.25) * 1000,
            nominal_s * 1000,
            nominal_s * (1 + 0.25) * 1000,
        ]

        for exp in expected_spacings_mm:
            assert any(abs(s - exp) < 1.0 for s in spacing_mm_values), (
                f"Expected spacing ~{exp:.1f} mm not found in {spacing_mm_values}"
            )


# ── Test: varies width within published band ───────────────────────────────


def test_sweep_plan_varies_width_within_published_band(tmp_path) -> None:
    """Width varies across 20 mm, 24 mm, 28 mm — the published optimum band."""
    with tempfile.TemporaryDirectory() as tmp_dir:
        project_path = _write_test_project(
            tmp_dir,
            design_parameters={
                "target_speed_m_s": 16.666666666666668,
                "groove_width_m": 0.024,
            },
        )
        out_path = os.path.join(tmp_dir, "sweep.csv")

        result = _run_sweep_plan(project_path, out_path)
        assert result.returncode == 0, f"sweep_plan.py failed: {result.stderr}"

        with open(out_path, newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            rows = list(reader)

        width_values = [int(r["width_mm"]) for r in rows]

        assert 20 in width_values, f"20 mm not found in {width_values}"
        assert 24 in width_values, f"24 mm not found in {width_values}"
        assert 28 in width_values, f"28 mm not found in {width_values}"


# ── Test: never varies depth ───────────────────────────────────────────────


def test_sweep_plan_never_varies_depth(tmp_path) -> None:
    """Depth is held at the project's depth and never varied."""
    with tempfile.TemporaryDirectory() as tmp_dir:
        project_path = _write_test_project(
            tmp_dir,
            design_parameters={
                "target_speed_m_s": 16.666666666666668,
                "groove_width_m": 0.024,
                "groove_depth_m": 0.004,
            },
        )
        out_path = os.path.join(tmp_dir, "sweep.csv")

        result = _run_sweep_plan(project_path, out_path)
        assert result.returncode == 0, f"sweep_plan.py failed: {result.stderr}"

        with open(out_path, newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            rows = list(reader)

        depth_values = [float(r["depth_mm"]) for r in rows]
        expected_depth = 4.0
        for d in depth_values:
            assert abs(d - expected_depth) < 0.01, (
                f"Expected depth ~{expected_depth} mm, got {d:.1f} mm"
            )


# ── Test: every row has rationale ──────────────────────────────────────────


def test_sweep_plan_every_row_has_rationale(tmp_path) -> None:
    """Every row in the sweep CSV has a non-empty rationale."""
    with tempfile.TemporaryDirectory() as tmp_dir:
        project_path = _write_test_project(
            tmp_dir,
            design_parameters={
                "target_speed_m_s": 16.666666666666668,
                "groove_width_m": 0.024,
            },
        )
        out_path = os.path.join(tmp_dir, "sweep.csv")

        result = _run_sweep_plan(project_path, out_path)
        assert result.returncode == 0, f"sweep_plan.py failed: {result.stderr}"

        with open(out_path, newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            rows = list(reader)

        for row in rows:
            assert row["rationale"], f"Row {row['config_id']} has empty rationale"
            # Check rationale starts with expected prefix
            rat = row["rationale"]
            assert (
                rat.startswith("speed")
                or rat.startswith("spacing")
                or rat.startswith("width")
                or rat.startswith("baseline")
            ), f"Rationale unexpected: {rat}"


# ── Test: output CSV is deterministic ──────────────────────────────────────


def test_sweep_plan_output_csv_is_deterministic(tmp_path) -> None:
    """Running the sweep plan generator twice produces identical CSV output."""
    with tempfile.TemporaryDirectory() as tmp_dir:
        project_path = _write_test_project(
            tmp_dir,
            design_parameters={
                "target_speed_m_s": 16.666666666666668,
                "groove_width_m": 0.024,
            },
        )
        out1 = os.path.join(tmp_dir, "sweep1.csv")
        out2 = os.path.join(tmp_dir, "sweep2.csv")

        result1 = _run_sweep_plan(project_path, out1)
        assert result1.returncode == 0, f"First run failed: {result1.stderr}"

        result2 = _run_sweep_plan(project_path, out2)
        assert result2.returncode == 0, f"Second run failed: {result2.stderr}"

        with open(out1, encoding="utf-8") as f1, open(out2, encoding="utf-8") as f2:
            content1 = f1.read()
            content2 = f2.read()
            assert content1 == content2, "Sweep plan output is not deterministic"


# ── Test: predictions match physics module ─────────────────────────────────


def test_sweep_plan_predictions_match_physics_module(tmp_path) -> None:
    """The predicted_frequency_hz column equals spacing_to_frequency for each
    row's parameters within float tolerance."""
    with tempfile.TemporaryDirectory() as tmp_dir:
        project_path = _write_test_project(
            tmp_dir,
            design_parameters={
                "target_speed_m_s": 16.666666666666668,
                "groove_width_m": 0.024,
            },
        )
        out_path = os.path.join(tmp_dir, "sweep.csv")

        result = _run_sweep_plan(project_path, out_path)
        assert result.returncode == 0, f"sweep_plan.py failed: {result.stderr}"

        with open(out_path, newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            rows = list(reader)

        for row in rows:
            spacing_m = float(row["spacing_mm"].strip()) / 1000.0
            width_m = float(row["width_mm"].strip()) / 1000.0
            speed_m_s = float(row["target_speed_kmh"].strip()) / 3.6
            expected = spacing_to_frequency(
                spacing_m=spacing_m,
                groove_width_m=width_m,
                speed_m_s=speed_m_s,
                calibration_factor=1.0,
            )
            actual = float(row["predicted_frequency_hz"])
            assert abs(actual - expected) < 1e-6, (
                f"Config {row['config_id']}: expected {expected:.6f}, got {actual:.6f}"
            )


# ── Test: warns when over budget ────────────────────────────────────────────


def test_sweep_plan_warns_when_over_budget(tmp_path) -> None:
    """When total configs exceed --budget-configs, a warning is printed."""
    with tempfile.TemporaryDirectory() as tmp_dir:
        project_path = _write_test_project(
            tmp_dir,
            design_parameters={
                "target_speed_m_s": 16.666666666666668,
                "groove_width_m": 0.024,
            },
        )
        out_path = os.path.join(tmp_dir, "sweep.csv")

        result = _run_sweep_plan(project_path, out_path, budget_configs=3)
        assert result.returncode == 0, f"sweep_plan.py failed: {result.stderr}"
        # The script prints warning to stdout
        assert "warning" in result.stdout.lower() or "exceed" in result.stdout.lower(), (
            f"Expected warning about budget, got stdout: {result.stdout!r}"
        )


# ── Test: does not choose configs to drop ──────────────────────────────────


def test_sweep_plan_does_not_choose_configs_to_drop(capsys, tmp_path) -> None:
    """The script does NOT drop configs; it only reports which to drop."""
    with tempfile.TemporaryDirectory() as tmp_dir:
        project_path = _write_test_project(
            tmp_dir,
            design_parameters={
                "target_speed_m_s": 16.666666666666668,
                "groove_width_m": 0.024,
            },
        )
        out_path = os.path.join(tmp_dir, "sweep.csv")

        result = _run_sweep_plan(project_path, out_path, budget_configs=3)
        assert result.returncode == 0, f"sweep_plan.py failed: {result.stderr}"

        # Read the CSV and verify it has more than 3 rows (the script does
        # not drop configs, it only warns)
        with open(out_path, newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            rows = list(reader)

        assert len(rows) > 3, (
            f"Expected more than 3 rows (script does not drop configs), got {len(rows)}"
        )
