# Constraint Rules

This document enumerates every hard and soft constraint enforced by the layout checker. Each rule has a unique identifier, a source reference, and a deterministic implementation in `constraints/checker.py`.

## Hard Constraints (Fail → block export)

| ID | Name | Condition | Source |
|----|------|-----------|--------|
| HC01 | positive_spacing | $s > 0$ for every note | Physics (spacing must be positive) |
| HC02 | minimum_grooves_per_note | $N \ge 1$ for every note | Audibility (at least one groove strike) |
| HC03 | max_road_length | total chainage $\le$ budget_m | Project parameter |
| HC04 | transition_zone_min | transition $\ge \max(p_i, p_{i+1})$ | Manufacturing (tire needs settling distance) |
| HC05 | depth_positive | depth > 0 | Physical |
| HC06 | width_positive | width > 0 | Physical |

## Soft Constraints (Warn → allow export)

| ID | Name | Condition | Source |
|----|------|-----------|--------|
| SC01 | spacing_below_min | $s < s_{min}$ where $s_{min} = 5$ mm | Grooving tool minimum (configurable) |
| SC02 | spacing_above_max | $s > s_{max}$ where $s_{max} = 500$ mm | Audibility / wavelength limit |
| SC03 | frequency_drift | predicted $f$ deviates > 5% from target | Perceptual threshold (configurable) |
| SC04 | narrow_groove_warning | width < 10 mm | Manufacturing durability |
| SC05 | shallow_depth_warning | depth < 3 mm | Wear rate concern |

## Adding a New Rule

Follow the `add-constraint-rule` skill. Every rule must:
1. Have a source (paper, standard, or project decision).
2. Be implemented as a pure function `check_<id>(layout) -> ConstraintResult`.
3. Have two tests: one passing, one failing fixture.
4. Be appended to this table.

## Configuration

Default thresholds are in `constraints/config.py` and can be overridden per project via the `constraint_parameters` field in `project.json`.