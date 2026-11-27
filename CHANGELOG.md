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

## [0.1.0] — TBD
First functional release: manual melody → layout → SVG/CSV/JSON export,
constraint checker, reproducible project file.