# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

**Theoretical proposal — not a construction specification. Requires professional civil, traffic, acoustics, and safety engineering review.**

## [Unreleased]

### Research
- research/ — instruments for a physical validation study, including measurement
  protocol, sweep plan generator, analysis harness, calibration report template,
  and validation verdict template.
- The study has not been executed. No verdict has been issued. No calibration
  revision has been applied.

### Dependencies
- matplotlib>=3.11.2 (runtime dependency for rendering and doctor checks).
- pandas>=2.2 (analysis harness only; not a runtime dependency of the CLI).

### Known limitations
- No physical validation has been performed. The research directory contains
  instruments for future work, not results.

---

### Added
- Complete error taxonomy with `remedy` property on all `MusicalRoadError` subclasses
- New error classes: `DoctorError` (exit code 4), `UnknownEstimatorError`
- `cli_format.py` module with `format_error`, `format_unexpected`, `print_error`
- Standardized error handling via `_run_command` decorator on all CLI commands
- `road doctor` command for environment health checks (Python, packages, project structure, Git)
- Exit code standardization: 0=success, 1=typed error, 2=unexpected bug, 4=doctor failure
- Architectural guard tests:
  - `test_no_untyped_exceptions.py` — enforces typed exceptions
  - `test_no_unnegated_validation_claim.py` — enforces "theoretical proposal" language
  - `test_safety_boundary_architectural.py` — enforces safety banner, no CAD, no subprocess in export
  - `test_error_formatting.py` — validates CLI error output
  - `test_doctor.py` — validates doctor command
  - `test_docs_in_sync.py` — validates documentation matches implementation
- Multi-stage Dockerfile (builder + runtime, non-root user)
- GitHub Actions CI workflow (lint, typecheck, test matrix, Docker, security)
- Consolidated Makefile with all targets
- `scripts/walkthrough.sh` end-to-end demonstration
- Complete documentation rewrite:
  - `README.md` — quick start, commands, safety boundary
  - `docs/onboarding.md` — step-by-step guide
  - `docs/error-catalog.md` — all errors with exit codes, args, remedies
  - `docs/release-checklist.md` — pre-release verification
  - `docs/constraint-rules.md` — stability policy added
- Constraint rules stability policy (stable within major version)

### Changed
- All CLI commands wrapped with standardized error handling
- Error messages now include structured details and actionable remedies
- `road compile`, `road optimize`, `road export`, `road reproduce`, validation commands simplified
- Removed manual try/except blocks in favor of decorator-based handling
- Version bumped to 1.0.0

### Fixed
- Reference fixture re-baselined at 60 km/h. At 50 km/h the reference
  melody's two highest notes (B4, C5) produce repetition distances
  below the 30 mm manufacturability floor; 60 km/h is the correct
  reference for a C4–C5 melody on a 24 mm-width road. SPEC.md F4
  updated accordingly. Old fixture hash
  69223616edb903377b643ee908264f3fd3d4ab24c17d28eb36cd43b0db616901,
  new hash 892ffe04b8cb08649fe068a35a52388b8ae8b609245d84dba90ab366e373864b.
  Added tests/integration/test_reference_invariant.py to prevent future drift.
- Pre-existing type errors in validation modules (documented as known)
- Line length issues in new code

### Security
- Matplotlib added as a runtime dependency; no other runtime dependencies added.
- `pip-audit` added as dev dependency
- Doctor command checks for vulnerabilities via pip-audit (optional)

### Removed
- No backward-incompatible removals (first stable release)

## [0.1.0] - 2026-11-XX (Pre-release)

### Added
- Core physics engine (frequency, duration calculations)
- Geometry compiler (layout, chainage, transitions)
- Constraint checker (5 hard, 3 soft constraints)
- Optimizer with explainable transformations (octave shift, duration compression, note drop, speed change)
- Melody ingestion (CSV/JSON) with validation
- Audio transcription (pYIN) with confidence tracking
- Project file format (provenance-complete JSON)
- SVG export with safety banner
- Validation module (sensitivity, uncertainty, benchmarks, FEM export, reports)
- Reproducibility verification
- CLI with 8 commands
- 341 tests passing
- Safety boundary enforcement

---

**Note:** Every output from this system includes the safety banner:
> Theoretical proposal — not a construction specification. Requires professional civil, traffic, acoustics, and safety engineering review.