# TASKS.md — Milestones and Current Work

## Milestone 0 — Foundation
- [x] Repo initialized, `uv`, `ruff`, `basedpyright`, `pytest` wired.
- [x] `physics/units.py` with unit-suffixed constants.
- [ ] Dimensional tests for `v/f` and `v·d`.
- [ ] Safety banner helper used by all exports.

## Milestone 1 — Musical Event Layer
- [ ] `MusicalEvent`, `Melody` Pydantic schemas.
- [ ] CSV and JSON manual ingestion.
- [ ] MIDI ↔ frequency utilities with table tests.
- [ ] `examples/reference_melody.csv` committed.

## Milestone 2 — Physics & Geometry
- [ ] `frequency_to_spacing` / `spacing_to_frequency` with positivity.
- [ ] `duration_to_length`.
- [ ] Layout compiler with transition zones.
- [ ] Chainage CSV export.
- [ ] Property tests (round-trip, monotonicity, infeasibility).

## Milestone 3 — Constraints & Optimizer
- [ ] Hard/soft rule framework.
- [ ] Encoded rules from `docs/constraint-rules.md`.
- [ ] Optimizer: octave shift → duration compression → note drop → speed rec.
- [ ] Transformation log schema and tests.

## Milestone 4 — Audio & Transcription
- [ ] Ingest with clipping/silence/preprocessing log.
- [ ] pYIN estimator + note segmentation.
- [ ] `road transcribe --review` confirmation gate.
- [ ] Benchmark report in `docs/transcription-benchmark.md`.

## Milestone 5 — Export & Provenance
- [ ] SVG renderer with safety banner.
- [ ] `grooves.csv` exporter.
- [ ] `project.json` schema + hashing.
- [ ] `road reproduce` with structured diff.

## Milestone 6 — Validation
- [ ] Sensitivity sweeps (speed, width, depth, spacing).
- [ ] Uncertainty propagation for every note.
- [ ] Comparison table against published 2.4% benchmark.
- [ ] FEM adapter interface (stub, no implementation).

## Milestone 7 — Hardening
- [ ] CLI consolidated under `road`.
- [ ] Error taxonomy complete with remedies.
- [ ] Integration tests end-to-end.
- [ ] `Dockerfile`, `Makefile`, CI green.
- [ ] Docs: physics derivation, constraint rules, schema.

## Known issues
- (none yet)

## Open research questions
- Does `k` vary with speed in a way the linear model misses?
- What is the minimum audible groove count per note in practice?
- How does tire tread pattern interact with groove width in the 20–30 mm range?