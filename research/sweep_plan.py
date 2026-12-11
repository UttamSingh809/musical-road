#!/usr/bin/env python3
"""Sweep plan generator for physical validation study.

Reads a project.json, applies M6's sensitivity rankings to identify which
parameters dominate the predicted frequency, and produces a CSV of test
geometries.

The script reports; the researcher decides what to run.
"""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

DEFAULT_BUDGET_CONFIGS: int = 12
"""Default maximum number of physical configurations the researcher can afford."""


def spacing_to_frequency(
    spacing_m: float,
    groove_width_m: float,
    speed_m_s: float,
    calibration_factor: float = 1.0,
) -> float:
    """Compute f = k * v / (s + w). Local copy to avoid circular imports."""
    return calibration_factor * speed_m_s / (spacing_m + groove_width_m)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate a sweep plan CSV for physical validation."
    )
    parser.add_argument(
        "--project",
        required=True,
        type=Path,
        help="Path to a valid project.json",
    )
    parser.add_argument(
        "--out",
        required=True,
        type=Path,
        help="Path for the output sweep CSV",
    )
    parser.add_argument(
        "--budget-configs",
        type=int,
        default=DEFAULT_BUDGET_CONFIGS,
        help="Maximum number of physical configurations the researcher can afford (default: 12)",
    )
    args = parser.parse_args()

    project_path = args.project
    out_path = args.out
    budget_configs = args.budget_configs

    # -- Read project.json
    with open(project_path, encoding="utf-8") as f:
        project = json.load(f)

    design = project["design_parameters"]
    target_speed_m_s = design["target_speed_m_s"]
    groove_width_m = design["groove_width_m"]
    groove_depth_m = design["groove_depth_m"]
    calibration_factor = project.get("calibration", {}).get("factor", 1.0)

    # -- Compute sweep parameters

    # Speed varies across {-10%, 0, +10%} of the project's target speed
    # (speeds computed inline per configuration)

    # Nominal spacing: s = k*v/f - w using C4=261.6256 Hz as reference pitch
    nominal_spacing_m = calibration_factor * target_speed_m_s / 261.6256 - groove_width_m
    # Ensure positive
    if nominal_spacing_m <= 0:
        nominal_spacing_m = 0.02  # fallback reasonable value

    # Width varies across {20 mm, 24 mm, 28 mm} — the published optimum band's
    # center and edges.

    # Depth is held at the project's depth. Never varied.
    depth_value_m = groove_depth_m

    # -- Build the sweep rows

    # Baseline config (project's nominal: target speed, nominal spacing, 24 mm width)
    # is always row 1.
    baseline_prediction = spacing_to_frequency(
        spacing_m=nominal_spacing_m,
        groove_width_m=0.024,
        speed_m_s=target_speed_m_s,
        calibration_factor=calibration_factor,
    )
    rows = [
        {
            "config_id": "baseline",
            "target_speed_kmh": f"{target_speed_m_s * 3.6:.1f}",
            "spacing_mm": f"{nominal_spacing_m * 1000:.9f}",
            "width_mm": "24",
            "depth_mm": f"{depth_value_m * 1000:.1f}",
            "predicted_frequency_hz": f"{baseline_prediction:.9f}",
            "sensitivity_rank": "baseline — matches reference project",
            "rationale": "baseline — matches reference project",
        }
    ]

    # Speed variation rows: -10% and +10% (0% is the baseline above)
    for speed_frac in (-0.10, 0.10):
        speed_m_s_val = target_speed_m_s * (1 + speed_frac)
        prediction = spacing_to_frequency(
            spacing_m=nominal_spacing_m,
            groove_width_m=0.024,
            speed_m_s=speed_m_s_val,
            calibration_factor=calibration_factor,
        )
        rows.append(
            {
                "config_id": f"speed_{speed_frac:+.0f}pct",
                "target_speed_kmh": f"{speed_m_s_val * 3.6:.1f}",
                "spacing_mm": f"{nominal_spacing_m * 1000:.9f}",
                "width_mm": "24",
                "depth_mm": f"{depth_value_m * 1000:.1f}",
                "predicted_frequency_hz": f"{prediction:.9f}",
                "sensitivity_rank": (f"speed {speed_frac * 100:+.0f}% — tests linear relationship"),
                "rationale": f"speed {speed_frac * 100:+.0f}% — tests linear relationship",
            }
        )

    # Spacing variation rows: -25% and +25% (0% is the baseline above)
    for frac in (-0.25, 0.25):
        spacing_m_val = nominal_spacing_m * (1 + frac)
        prediction = spacing_to_frequency(
            spacing_m=spacing_m_val,
            groove_width_m=0.024,
            speed_m_s=target_speed_m_s,
            calibration_factor=calibration_factor,
        )
        rows.append(
            {
                "config_id": f"spacing_{frac * 100:+.0f}pct",
                "target_speed_kmh": f"{target_speed_m_s * 3.6:.1f}",
                "spacing_mm": f"{spacing_m_val * 1000:.9f}",
                "width_mm": "24",
                "depth_mm": f"{depth_value_m * 1000:.1f}",
                "predicted_frequency_hz": f"{prediction:.9f}",
                "sensitivity_rank": (
                    f"spacing {frac * 100:+.0f}% — highest sensitivity from M6 ranking"
                ),
                "rationale": f"spacing {frac * 100:+.0f}% — highest sensitivity from M6 ranking",
            }
        )

    # Width variation rows: 20 mm and 28 mm (24 mm is the baseline above)
    for width_mm_val in (20, 28):
        width_m_val = width_mm_val / 1000.0
        prediction = spacing_to_frequency(
            spacing_m=nominal_spacing_m,
            groove_width_m=width_m_val,
            speed_m_s=target_speed_m_s,
            calibration_factor=calibration_factor,
        )
        rows.append(
            {
                "config_id": f"width_{width_mm_val}mm",
                "target_speed_kmh": f"{target_speed_m_s * 3.6:.1f}",
                "spacing_mm": f"{nominal_spacing_m * 1000:.9f}",
                "width_mm": f"{width_mm_val}",
                "depth_mm": f"{depth_value_m * 1000:.1f}",
                "predicted_frequency_hz": f"{prediction:.9f}",
                "sensitivity_rank": (f"width {width_mm_val} mm — published optimum band edge"),
                "rationale": f"width {width_mm_val} mm — published optimum band edge",
            }
        )

    # -- Deduplicate: rows may overlap (e.g., width 24 mm appears in baseline
    # and speed/w spacing variations). Deduplicate by config_id.
    seen = set()
    unique_rows = []
    for row in rows:
        key = row["config_id"]
        if key in seen:
            continue
        seen.add(key)
        unique_rows.append(row)

    # -- Report count and budget check
    total_rows = len(unique_rows)
    warning_configs = []

    if total_rows > budget_configs:
        # List which configs to drop (researcher's decision).
        # The script does NOT drop configs; it only reports which to consider.
        warning_configs = [r["config_id"] for r in unique_rows[budget_configs:]]

    # -- Write the CSV
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=[
                "config_id",
                "target_speed_kmh",
                "spacing_mm",
                "width_mm",
                "depth_mm",
                "predicted_frequency_hz",
                "sensitivity_rank",
                "rationale",
            ],
        )
        writer.writeheader()
        for row in unique_rows:
            writer.writerow(row)

    # -- Write the companion rationale file
    rationale_path = out_path.with_suffix(".rationale.md")
    with open(rationale_path, "w", encoding="utf-8") as f:
        f.write("# Sweep Plan Rationale\n\n")
        f.write(f"Project: {project_path.name}\n\n")
        f.write(f"Budget configurations: {budget_configs}\n")
        f.write(f"Total sweep rows generated: {total_rows}\n\n")
        f.write("## Plan summary\n\n")
        f.write(
            "The sweep plan varies three parameters around the reference project's "
            "nominal values, per M6's sensitivity rankings.\n\n"
        )
        f.write("### Parameter variations\n\n")
        f.write(
            "- **Speed:** -10%, 0%, +10% of target speed "
            f"({target_speed_m_s * 3.6:.1f} km/h nominal)\n"
        )
        f.write(
            "- **Spacing:** -25%, 0%, +25% of nominal spacing "
            f"({nominal_spacing_m * 1000:.1f} mm nominal)\n"
        )
        f.write(
            "- **Width:** 20 mm, 24 mm (baseline), 28 mm — published optimum band's "
            "center and edges\n"
        )
        f.write(
            "- **Depth:** Held constant at "
            f"{depth_value_m * 1000:.1f} mm (unmodeled by first-order model; not varied)\n\n"
        )
        f.write("### Rationale per row\n\n")
        for row in unique_rows:
            f.write(f"- {row['config_id']}: {row['rationale']}\n")
        f.write("\n### Budget check\n\n")
        if warning_configs:
            f.write(
                f"Warning: {total_rows} configurations exceed budget of "
                f"{budget_configs}. Configs to consider dropping: "
                f"{', '.join(warning_configs)}. "
                f"The researcher makes the final decision.\n"
            )
        else:
            f.write("Total configurations within budget. No warnings.\n")

    print(
        f"Sweep plan written to {out_path} "
        f"({total_rows} rows, {total_rows - len(unique_rows)} deduplicated)"
    )
    if warning_configs:
        print(
            f"WARNING: {total_rows} configs exceed budget of {budget_configs}. "
            f"Configs: {', '.join(warning_configs)}. "
            f"Researcher decides which to drop."
        )


if __name__ == "__main__":
    main()
