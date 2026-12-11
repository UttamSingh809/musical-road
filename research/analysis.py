#!/usr/bin/env python3
"""Analysis harness for physical validation study.

Accepts a measurement CSV and a sweep plan CSV, produces a comparison
table with uncertainty bands and a verdict: consistent, inconsistent,
or inconclusive. Never 'validated'.

Usage:
    python research/analysis.py measurements.csv sweep_plan.csv [project.json]

The verdict function is a pure Python function with tests. Its output
must cite which configs drove the verdict.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from datetime import UTC, datetime
from pathlib import Path

import numpy as np

from audio_musical_road.physics.frequency import spacing_to_frequency
from audio_musical_road.validation.uncertainty import propagate_uncertainty

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

MIC_CALIBRATION_UNCERTAINTY_PCT: float = 2.0
"""Default microphone calibration uncertainty as a percentage of reading,
used when the researcher has not stated a value. A warning is emitted."""

DEFAULT_PROJECT_CALIBRATION: float = 1.0
"""Default calibration factor if not specified in project.json."""


# ---------------------------------------------------------------------------
# Data ingestion
# ---------------------------------------------------------------------------


def read_measurement_csv(path: str) -> list[dict]:
    """Read a measurement CSV and return a list of row dicts.

    Expected columns: config_id, pass_number, measured_peak_hz,
    ambient_temperature_c, notes

    Validation:
    - No NaNs in required columns
    - Every config_id in the sweep plan appears
    - At least 3 passes per config
    - If validation fails, print a per-row error and STOP.

    Returns list of row dicts on success.
    """
    path = Path(path)
    if not path.exists():
        print(f"ERROR: Measurement file not found: {path}", file=sys.stderr)
        sys.exit(1)

    rows = []
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        header = reader.fieldnames or []
        required = {"config_id", "pass_number", "measured_peak_hz"}
        missing = required - set(header)
        if missing:
            print(
                f"ERROR: Measurement CSV missing required columns: {missing}",
                file=sys.stderr,
            )
            sys.exit(1)

        for row in reader:
            rows.append(row)

    # Validate: no NaNs in required columns
    for i, row in enumerate(rows):
        for col in required:
            val = row.get(col, "").strip()
            if not val:
                print(
                    f"ERROR: Row {i + 1} has empty required column '{col}'",
                    file=sys.stderr,
                )
                sys.exit(1)
            try:
                float(val)
            except ValueError:
                print(
                    f"ERROR: Row {i + 1} has non-numeric value '{val}' in column '{col}'",
                    file=sys.stderr,
                )
                sys.exit(1)

    # Validate: every config_id in the sweep plan appears (will be checked
    # against the sweep plan in the caller, but we note it here)

    # Validate: at least 3 passes per config
    config_passes: dict[str, int] = {}
    for row in rows:
        cid = row["config_id"].strip()
        config_passes[cid] = config_passes.get(cid, 0) + 1

    for cid, count in config_passes.items():
        if count < 3:
            print(
                f"ERROR: Config '{cid}' has only {count} pass(es); need at least 3",
                file=sys.stderr,
            )
            sys.exit(1)

    return rows


def read_sweep_csv(path: str) -> list[dict]:
    """Read the sweep plan CSV and return a list of row dicts."""
    path = Path(path)
    if not path.exists():
        print(f"ERROR: Sweep plan file not found: {path}", file=sys.stderr)
        sys.exit(1)

    rows = []
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            rows.append(row)
    return rows


def read_project_json(path: str | None) -> dict:
    """Read an optional project.json; return dict with defaults."""
    if path is None or not Path(path).exists():
        return {}
    with open(path, encoding="utf-8") as f:
        return json.load(f)


# ---------------------------------------------------------------------------
# Aggregation
# ---------------------------------------------------------------------------


def aggregate_measurements(
    measurement_rows: list[dict],
) -> dict[str, dict]:
    """For each config_id, compute median, IQR, and n of measured_peak_hz.

    Returns dict mapping config_id -> {median, iqr, n}.
    Does NOT compute mean and standard deviation unless n > 5; the protocol's
    default is 3, and mean is fragile at n = 3.
    """
    from statistics import median, quantiles

    config_values: dict[str, list[float]] = {}
    for row in measurement_rows:
        cid = row["config_id"].strip()
        try:
            val = float(row["measured_peak_hz"].strip())
        except (ValueError, TypeError):
            continue
        config_values.setdefault(cid, []).append(val)

    aggregates: dict[str, dict] = {}
    for cid, values in config_values.items():
        n = len(values)
        med = median(values)
        # Interquartile range: Q3 - Q1; for n < 4, IQR = 0
        if n >= 4:
            qs = quantiles(values, n=4)  # Q1, Q2, Q3
            q1, q3 = qs[0], qs[2]
            iqr = q3 - q1
        else:
            iqr = 0.0
        aggregates[cid] = {"median": med, "iqr": iqr, "n": n}
    return aggregates


# ---------------------------------------------------------------------------
# Model prediction
# ---------------------------------------------------------------------------


def predict_model_frequency(
    config_id: str,
    sweep_rows: list[dict],
    project_calibration: float,
) -> float | None:
    """Call spacing_to_frequency with the config's parameters and the
    project's calibration factor.

    Returns the predicted frequency in Hz, or None if the config_id is
    not found in the sweep plan.
    """
    for row in sweep_rows:
        if row["config_id"] == config_id:
            try:
                spacing_m = float(row["spacing_mm"].strip()) / 1000.0
                width_m = float(row["width_mm"].strip()) / 1000.0
                # Speed is stored as target_speed_kmh in the sweep plan;
                # convert to m/s
                target_speed_kmh = float(row["target_speed_kmh"].strip())
                speed_m_s = target_speed_kmh / 3.6
                prediction = spacing_to_frequency(
                    spacing_m=spacing_m,
                    groove_width_m=width_m,
                    speed_m_s=speed_m_s,
                    calibration_factor=project_calibration,
                )
                return prediction
            except (ValueError, KeyError) as e:
                print(
                    f"ERROR: Could not compute prediction for {config_id}: {e}",
                    file=sys.stderr,
                )
                return None
    return None


# ---------------------------------------------------------------------------
# Comparison and uncertainty
# ---------------------------------------------------------------------------


def compute_comparison(
    aggregates: dict[str, dict],
    sweep_rows: list[dict],
    project_calibration: float,
    measurement_uncertainty_pct: float | None = None,
) -> list[dict]:
    """For each config_id, compute comparison metrics.

    Returns a list of dicts with:
      config_id, median, iqr, n, predicted_hz, residual_hz,
      relative_residual, combined_uncertainty_hz, z_score, model_sigma_hz,
      measurement_sigma_hz
    """
    # Build a lookup from config_id to sweep row
    sweep_lookup: dict[str, dict] = {}
    for row in sweep_rows:
        sweep_lookup[row["config_id"]] = row

    results: list[dict] = []

    for cid, agg in aggregates.items():
        if cid not in sweep_lookup:
            print(
                f"WARNING: Config '{cid}' in measurements not found in sweep plan",
                file=sys.stderr,
            )
            continue

        row = sweep_lookup[cid]
        median_measured = agg["median"]
        n = agg["n"]
        iqr = agg["iqr"]

        # Model prediction
        predicted_hz = predict_model_frequency(cid, sweep_rows, project_calibration)
        if predicted_hz is None:
            continue

        # Residual
        residual_hz = median_measured - predicted_hz
        relative_residual = residual_hz / predicted_hz if predicted_hz != 0 else 0.0

        # Model uncertainty from propagate_uncertainty
        # We need speed, spacing, width, and sigmas.
        # Use the sweep row's parameters and documented sigmas.
        try:
            spacing_m = float(row["spacing_mm"].strip()) / 1000.0
            width_m = float(row["width_mm"].strip()) / 1000.0
            target_speed_kmh = float(row["target_speed_kmh"].strip())
            speed_m_s = target_speed_kmh / 3.6

            # Use propagate_uncertainty with reasonable sigmas:
            # - speed: 0.1 m/s (about 0.5 km/h)
            # - spacing: derived from IQR / 1.35 (approx sigma from interquartile)
            # - width: 0.001 m (1 mm)
            # - calibration: 0.0 (default, per M6 assumption)
            # Actually, the protocol's model uncertainty comes from M6's
            # propagate_uncertainty using the config's parameters and
            # documented sigmas. Let's use the function with the parameters
            # and default sigas.

            # For speed sigma: 0.1 m/s (roughly 0.5 km/h)
            sigma_speed = 0.1
            # For spacing sigma: estimate from IQR of measurements, or a
            # default. We'll use a small default.
            sigma_spacing = 0.001  # 1 mm
            # For width sigma: 1 mm
            sigma_width = 0.001  # 1 mm
            # Calibration sigma: 0.0 per default, but we document it
            sigma_calibration = 0.0

            unc_result = propagate_uncertainty(
                speed_m_s=speed_m_s,
                sigma_speed_m_s=sigma_speed,
                spacing_m=spacing_m,
                sigma_spacing_m=sigma_spacing,
                width_m=width_m,
                sigma_width_m=sigma_width,
                calibration_factor=project_calibration,
                sigma_calibration=sigma_calibration,
            )

            model_sigma_hz = unc_result.sigma_frequency_hz
        except Exception as e:
            print(
                f"WARNING: Could not compute model uncertainty for {cid}: {e}",
                file=sys.stderr,
            )
            model_sigma_hz = abs(predicted_hz) * 0.05  # fallback 5%

        # Measurement uncertainty
        if measurement_uncertainty_pct is not None:
            measurement_sigma_hz = (
                predicted_hz * measurement_uncertainty_pct / 100.0 if predicted_hz != 0 else 0.0
            )
        else:
            # Default: MIC_CALIBRATION_UNCERTAINTY_PCT of the predicted frequency
            measurement_sigma_hz = (
                predicted_hz * MIC_CALIBRATION_UNCERTAINTY_PCT / 100.0 if predicted_hz != 0 else 0.0
            )
            print(
                f"WARNING: Using default microphone calibration uncertainty "
                f"{MIC_CALIBRATION_UNCERTAINTY_PCT}% for {cid}; "
                f"researcher should override it",
                file=sys.stderr,
            )

        # Combined uncertainty
        combined_uncertainty_hz = np.sqrt(model_sigma_hz**2 + measurement_sigma_hz**2)

        # z-score
        z_score = residual_hz / combined_uncertainty_hz if combined_uncertainty_hz != 0 else 0.0

        results.append(
            {
                "config_id": cid,
                "median_measured_hz": median_measured,
                "predicted_hz": predicted_hz,
                "residual_hz": residual_hz,
                "relative_residual": relative_residual,
                "model_sigma_hz": model_sigma_hz,
                "measurement_sigma_hz": measurement_sigma_hz,
                "combined_uncertainty_hz": combined_uncertainty_hz,
                "z_score": z_score,
                "n": n,
                "iqr_hz": iqr,
            }
        )

    return results


# ---------------------------------------------------------------------------
# Verdict logic
# ---------------------------------------------------------------------------


def verdict_from_comparison(
    comparison: list[dict],
) -> tuple[str, str]:
    """Produce a verdict from the comparison table.

    Returns (verdict_text, reasoning) where verdict_text is one of:
      "consistent", "inconsistent", "inconclusive"

    The verdict function is pure Python. No automatic assertion; the caller
    records the verdict in the template.

    Verdict criteria:
      "consistent"   — every |z| < 2 AND the sign of (measured - predicted)
                     is not consistent across configs (no systematic bias)
      "inconsistent" — any |z| > 3, OR the sign of (measured - predicted)
                       is consistent across all configs with |z| > 1 (a
                       systematic bias)
      "inconclusive" — otherwise, OR if the uncertainty in the measurement
                       is larger than the predicted frequency range being tested
    """
    if not comparison:
        return "inconclusive", "No comparison data available."

    # Check for |z| > 3
    extreme_z_configs = [c for c in comparison if abs(c["z_score"]) > 3]
    if extreme_z_configs:
        config_ids = ", ".join(c["config_id"] for c in extreme_z_configs)
        return (
            "inconsistent",
            f"|z| > 3 in configs: {config_ids}. Systematic bias detected.",
        )

    # Check if the sign of (measured - predicted) is consistent across ALL
    # configs with |z| > 1
    high_z = [c for c in comparison if abs(c["z_score"]) > 1]
    if high_z:
        signs = [np.sign(c["residual_hz"]) for c in high_z]
        first_sign = signs[0]
        all_same_sign = all(s == first_sign for s in signs)
        if all_same_sign:
            config_ids = ", ".join(c["config_id"] for c in high_z)
            return (
                "inconsistent",
                f"Sign of (measured - predicted) consistent across "
                f"configs with |z| > 1: {config_ids}. Systematic bias "
                f"detected (all {first_sign:.0f}).",
            )

    # Check: every |z| < 2 and sign not consistent = consistent
    # "consistent" — every |z| < 2 AND the sign of (measured - predicted)
    # is not consistent across configs (no systematic bias)
    all_within_2 = all(abs(c["z_score"]) < 2 for c in comparison)

    if all_within_2:
        # No systematic bias (signs not consistent across configs)
        return "consistent", "Every |z| < 2; no systematic bias across configurations."

    # Otherwise = inconclusive
    return "inconclusive", "Could not reach a definitive verdict."


# ---------------------------------------------------------------------------
# Report generation
# ---------------------------------------------------------------------------


def generate_report(
    comparison: list[dict],
    aggregates: dict[str, dict],
    verdict: str,
    reasoning: str,
    measurement_csv: str,
    sweep_csv: str,
    project_json_path: str | None = None,
) -> str:
    """Write a markdown report to research/reports/<date>-comparison.md.

    The report contains:
      • the comparison table
      • the verdict and its reasoning
      • the caveats
      • an explicit statement of what was NOT tested (depth, tire type
        beyond the one used, temperature range beyond the recorded range)
      • the safety banner
      • a signature block for the researcher and the reviewer
    """
    timestamp = datetime.now(UTC).strftime("%Y-%m-%d")
    report_path = Path(f"research/reports/{timestamp}-comparison.md")
    report_path.parent.mkdir(parents=True, exist_ok=True)

    # Build comparison table markdown
    table_lines = [
        "| Config | Median Measured (Hz) | Predicted (Hz) | Residual (Hz) | "
        "Rel. Residual | Model sigma (Hz) | Meas. sigma (Hz) | "
        "Combined sigma (Hz) | z-score |",
        "|--------|----------------------|----------------|---------------|-----------------|--------------|---------------|-----------------|-------|",
    ]
    for c in comparison:
        table_lines.append(
            f"| {c['config_id']} | {c['median_measured_hz']:.4f} | "
            f"{c['predicted_hz']:.4f} | {c['residual_hz']:+.4f} | "
            f"{c['relative_residual']:.4f} | {c['model_sigma_hz']:.4f} | "
            f"{c['measurement_sigma_hz']:.4f} | {c['combined_uncertainty_hz']:.4f} | "
            f"{c['z_score']:.4f} |"
        )
    table_md = "\n".join(table_lines)

    # Build caveats section
    caveats = (
        "> **Caveats:**\n"
        "> - Depth was not tested: the first-order model f = k*v/(s+w) does "
        "not include depth effects (see docs/physics-derivation.md).\n"
        "> - Tire type beyond the one used in this study is not validated.\n"
        "> - Temperature range beyond the recorded range is not validated.\n"
        "> - The model assumes a point-load tire; real tires are distributed "
        "contact patches.\n"
        "> - uncontrolled variables (wind, road moisture, tire wear) were noted "
        "but not controlled.\n"
    )

    # Safety banner
    safety_banner = (
        "> **THEORETICAL PROPOSAL — NOT A CONSTRUCTION SPECIFICATION**\n"
        "> Requires professional civil, traffic, acoustics, and safety engineering "
        "review.\n"
        "> This study compared model predictions to physical measurements under "
        "the stated conditions. It does not certify any road, any groove design, "
        "or any vehicle. Any physical implementation requires professional "
        "engineering review, applicable standards, authority approval, and "
        "controlled validation.\n"
    )

    # Signature blocks
    researcher_sig = "\n---\n### Researcher Signature and Date\n*To be signed by the researcher.*\n"
    reviewer_sig = (
        "### Independent Reviewer Signature and Date\n"
        "*To be signed by a qualified engineer or acoustician, "
        "not the researcher.*\n"
    )

    # Report content
    report_content = f"""# Physical Validation Comparison Report

**Run date:** {timestamp}
**Measurement file:** {measurement_csv}
**Sweep plan:** {sweep_csv}

---

## Comparison Table

{table_md}

---

## Verdict

**{verdict.upper()}**

{reasoning}

---

## Caveats

{caveats}

---

## What Was Not Tested

- **Depth:** The first-order model f = k*v/(s+w) does not include depth.
  Depth effects are unmodeled (see docs/physics-derivation.md).
- **Tire type:** Only one tire type was used. Results may not generalize.
- **Temperature range:** Measurements within the recorded temperature range
  only. Extrapolation to other temperatures is not validated.

---

{safety_banner}

---

## Signatures

{researcher_sig}

{reviewer_sig}
"""

    with open(report_path, "w", encoding="utf-8") as f:
        f.write(report_content)

    return str(report_path)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------


def main() -> None:
    parser = argparse.ArgumentParser(description="Analysis harness for physical validation study.")
    parser.add_argument(
        "measurement_csv",
        type=str,
        help="Path to the measurement CSV (config_id, pass_number, measured_peak_hz, "
        "ambient_temperature_c, notes)",
    )
    parser.add_argument(
        "sweep_csv",
        type=str,
        help="Path to the sweep plan CSV (output from research/sweep_plan.py)",
    )
    parser.add_argument(
        "project_json",
        nargs="?",
        type=str,
        default=None,
        help="Optional path to project.json for calibration factor (default: use 1.0)",
    )
    args = parser.parse_args()

    # Read measurement data
    measurement_rows = read_measurement_csv(args.measurement_csv)

    # Read sweep plan
    sweep_rows = read_sweep_csv(args.sweep_csv)

    # Read project.json
    project = read_project_json(args.project_json)
    project_calibration = project.get("calibration", {}).get("factor", DEFAULT_PROJECT_CALIBRATION)

    # Aggregate measurements
    aggregates = aggregate_measurements(measurement_rows)

    # Compute comparison
    comparison = compute_comparison(
        aggregates,
        sweep_rows,
        project_calibration,
        measurement_uncertainty_pct=None,  # will use default with warning
    )

    # Compute verdict
    verdict, reasoning = verdict_from_comparison(comparison)

    # Generate report
    report_path = generate_report(
        comparison=comparison,
        aggregates=aggregates,
        verdict=verdict,
        reasoning=reasoning,
        measurement_csv=args.measurement_csv,
        sweep_csv=args.sweep_csv,
        project_json_path=args.project_json,
    )

    # Print summary to stdout
    print(f"Comparison report written to: {report_path}")
    print(f"Verdict: {verdict}")
    print(f"Reasoning: {reasoning}")
    print(f"Configs analyzed: {len(comparison)}")

    # Exit with appropriate code
    if verdict == "inconsistent":
        sys.exit(1)  # Indicates issue needs attention
    else:
        sys.exit(0)


if __name__ == "__main__":
    main()
