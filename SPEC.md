# SPEC.md — Feature Requirements and Acceptance Criteria

## F1. Manual melody ingestion
- **Input:** CSV or JSON matching the documented schema.
- **Acceptance:** valid file → typed `Melody`; invalid file → typed error
  naming the offending row and field. Round-trip JSON export is byte-stable
  for the same melody.

## F2. MIDI ↔ frequency conversion
- **Acceptance:** A4 = 440 Hz, A5 = 880 Hz, A3 = 220 Hz within 1e-6.
  Inverse returns nearest MIDI note. Tests cover the full 21–108 range.

## F3. Physics engine
- **Acceptance:** `frequency_to_spacing` and `spacing_to_frequency` round-trip
  within 1e-9 relative. `v/f <= w` raises `InfeasibleFrequencyError`.
  Dimensional tests pass for every public physics function.

## F4. Layout compiler
- **Acceptance:** reference melody at 50 km/h, width 24 mm, depth 4 mm
  produces a chainage CSV with strictly increasing chainage, positive
  groove counts per note, and transition zones >= one repetition distance.
  Output hash is stable across runs on the same machine and across
  supported platforms (verified in CI).

## F5. Constraint checker
- **Acceptance:** each hard rule has a failing fixture and a passing fixture.
  Soft rules emit `Warn` but do not block export. The rule list is
  enumerated in `docs/constraint-rules.md` with sources.

## F6. Feasibility optimizer
- **Acceptance:** for the infeasible fixtures, the optimizer either
  produces a feasible layout with a complete transformation log, or exits
  with a message naming the unresolved constraint. It never returns a
  layout without the log.

## F7. Audio transcription
- **Acceptance:** on the three synthetic fixtures, pYIN reports octave-error
  rate, missed-note rate, and false-note rate. On the reference real
  recording, the review CLI lists detected notes with confidence and
  requires explicit `confirm` before pipeline entry.

## F8. Export
- **Acceptance:** `road export` writes `layout.svg`, `grooves.csv`,
  `project.json`. SVG contains the safety banner. JSON contains the full
  `ProjectFile` schema and passes schema validation.

## F9. Reproducibility
- **Acceptance:** `road reproduce examples/reference_project.json`
  exits 0 with matching hashes on a clean checkout. A deliberate parameter
  change exits 1 with a structured diff.

## F10. Error behavior
- **Acceptance:** every public entry point that can fail has a test
  asserting the typed exception and the message substring.

## Non-functional acceptance
- CLI `--help` lists all subcommands.
- `pytest`, `ruff check`, `ruff format --check`, `basedpyright` pass in CI.
- No network access at runtime.
- No file writes outside `--out` and the gitignored `data/`.