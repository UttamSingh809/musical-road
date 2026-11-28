# Constraint Rules

This document enumerates every hard and soft constraint enforced by the layout checker. Each rule has a unique identifier, a source reference, and a deterministic implementation in `constraints/rules.py`.

## Stability Policy

**Constraint rules are stable within a major version.** Once released in v1.0.0:

- Rule IDs (HC01, SC01, etc.) will not change
- Rule semantics (condition, severity) will not change
- New rules may be added in minor versions (v1.1, v1.2)
- Rule removal or behavior change requires major version (v2.0)
- Threshold values are fixed per version; calibration updates create new rule IDs

This ensures that a project.json validated against v1.0.0 constraints will produce the same pass/fail results when re-validated with the same version.

## Hard Constraints (Fail → block export)

| ID | Name | Condition | Source |
|----|------|-----------|--------|
| HC01 | speed_in_range | v ∈ [40, 60] km/h | 2024 FEM study of tire-groove vibro-acoustic behavior: optimal range 40-60 km/h |
| HC02 | groove_depth_in_range | depth ∈ [3, 5] mm | 2024 FEM study of tire-groove vibro-acoustic behavior: 3-5 mm depth optimum |
| HC03 | groove_width_minimum | width ≥ 20 mm | 2024 FEM study of tire-groove vibro-acoustic behavior: ≥20 mm width optimum |
| HC04 | repetition_distance_min | repetition_distance ≥ 30 mm for every segment | Project decision: minimum repetition 30 mm |
| HC05 | road_length_budget | total_length ≤ budget_m (if budget set) | Project parameter: road_length_budget_m |

## Soft Constraints (Warn → allow export)

| ID | Name | Condition | Source |
|----|------|-----------|--------|
| SC01 | tight_tolerance | repetition_distance within 2 mm of minimum (i.e., < 32 mm) | Airport grooving spec: +/-2 mm center-to-center tolerance |
| SC02 | note_duration_minimum | event.duration_s ≥ 100 ms | Audibility threshold: minimum note duration 100 ms |
| SC03 | large_interval | adjacent pitch interval ≤ 12 semitones | Perceptual threshold: large interval > 12 semitones |

## Rule Implementation Details

### HC01: speed_in_range
- **Function**: `check_speed_in_range`
- **Parameters**: `speed_min_m_s = 40_000/3600`, `speed_max_m_s = 60_000/3600`
- **Severity**: FAIL
- **Applies to**: Entire layout (single check)

### HC02: groove_depth_in_range
- **Function**: `check_groove_depth_in_range`
- **Parameters**: `depth_min_m = 0.003`, `depth_max_m = 0.005`
- **Severity**: FAIL
- **Applies to**: Entire layout (single check)

### HC03: groove_width_minimum
- **Function**: `check_groove_width_minimum`
- **Parameters**: `width_min_m = 0.020`
- **Severity**: FAIL
- **Applies to**: Entire layout (single check)

### HC04: repetition_distance_min
- **Function**: `check_repetition_distance_min`
- **Parameters**: `min_repetition_distance_m = 0.030`
- **Severity**: FAIL
- **Applies to**: Per segment (one result per violating segment)

### HC05: road_length_budget
- **Function**: `check_road_length_budget`
- **Parameters**: `road_length_budget_m` (optional, None = no check)
- **Severity**: FAIL
- **Applies to**: Entire layout (single check, skipped if budget is None)

### SC01: tight_tolerance
- **Function**: `check_tight_tolerance`
- **Parameters**: `tight_tolerance_margin_m = 0.002` (warn when rep < min_rep + margin)
- **Severity**: WARN
- **Applies to**: Per segment (one result per violating segment)

### SC02: note_duration_minimum
- **Function**: `check_note_duration_minimum`
- **Parameters**: `min_note_duration_s = 0.100`
- **Severity**: WARN
- **Applies to**: Per event (one result per violating event)

### SC03: large_interval
- **Function**: `check_large_interval`
- **Parameters**: `large_interval_semitones = 12`
- **Severity**: WARN
- **Applies to**: Per adjacent event pair (one result per violating interval)

## Configuration

Default thresholds are in `constraints/rules.py` in the `DesignParameters` dataclass and can be overridden per project via the `constraint_parameters` field in `project.json` (future milestone).

## Adding a New Rule

Follow the `add-constraint-rule` skill. Every rule must:
1. Have a source (paper, standard, or project decision).
2. Be implemented as a pure function `check_<id>(layout, params, melody?) -> RuleOutcome`.
3. Have two tests: one passing, one failing fixture.
4. Be appended to this table.

## Open Questions

- The 30 mm minimum repetition distance is a project decision. Should it be calibrated to measured tire-groove interaction data?
- The 100 ms minimum note duration is based on audibility thresholds. Should it be frequency-dependent?
- The 12-semitone large interval threshold is a perceptual heuristic. Should it be based on psychoacoustic masking data?