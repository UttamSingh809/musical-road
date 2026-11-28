# CHANGELOG.md

All notable changes to this project are documented here.
Format: Keep a Changelog. Versioning: SemVer.

## [Unreleased]

### Added
- Initial repository scaffolding: `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`,
  `.claude/rules/`, `.claude/skills/`, `docs/` references.
- `ARCHITECTURE.md`, `SPEC.md`, `SECURITY.md`, `TASKS.md`.

### Physics
- Added `physics/calibration.py`: `CalibrationParameters` model and `DEFAULT_CALIBRATION_FACTOR = 1.0`.
- Added `physics/frequency.py`: `frequency_to_spacing`, `spacing_to_frequency`, `repetition_distance_m` with `InfeasibleFrequencyError` for `v/f <= w`.
- Added `physics/duration.py`: `duration_to_length` (L = v·d).

### Calibration
- (nothing yet)

### Validation (Milestone 6)
- Added `validation/sensitivity.py`: one-at-a-time sweeps for speed, width, spacing, depth with rankings and analytical derivatives (`df/dv`, `df/ds`, `df/dw`, `df/dk`).
- Added `validation/uncertainty.py`: first-order uncertainty propagation `σ_f² = f²[(σ_v/v)² + (σ_k/k)² + (σ_s+σ_w)²/(s+w)²]` with contribution breakdown and assumptions.
- Added `validation/benchmark.py`: 6 reference benchmarks from published musical road installations (Hokkaido, Lancaster, Anyang, Jingxin, Willem) with tolerance comparison.
- Added `validation/fem_adapter.py`: ABAQUS/ANSYS/JSON export packets with material properties, geometry, and safety banner.
- Added `validation/report.py`: comprehensive Markdown report generator with all analysis sections.
- Added CLI commands: `road validation sensitivity`, `road validation uncertainty`, `road validation benchmark`, `road validation fem-export`, `road validation report`.
- Added safety banner to all validation outputs.

## [0.1.0] — TBD
First functional release: manual melody → layout → SVG/CSV/JSON export,
constraint checker, reproducible project file.