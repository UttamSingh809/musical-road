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
- **Acceptance:** reference melody at 60 km/h, width 24 mm, depth 4 mm
  produces a chainage CSV with strictly increasing chainage, positive
  groove counts per note, and transition zones >= one repetition distance.
  Output hash is stable across runs on the same machine and across
  supported platforms (verified in CI).
- Optional `road compile --preserve-rests` preserves inter-event gaps of at
  least 20 ms as additional ungrooved transition length. The default packed
  mode leaves layout and project artifacts unchanged.

### Notes

> **Note (v1.1.1):** The reference speed is 60 km/h, not 50 km/h. At 50 km/h
> the reference melody's highest two notes fall below the 30 mm
> repetition-distance floor. 60 km/h is the canonical reference selected
> from the published 40–60 km/h optimum; at that speed the full C4–C5
> reference melody is feasible at 24 mm width.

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

## F11. Validation
- **Sensitivity:** `road validation sensitivity` runs one-at-a-time sweeps
  (speed ±10%, width ±10%, spacing ±10%, depth range) for each segment.
  Outputs rankings by fractional frequency change and analytical derivatives.
- **Uncertainty:** `road validation uncertainty` runs first-order propagation
  (σ_f² = f²[(σ_v/v)² + (σ_k/k)² + (σ_s+σ_w)²/(s+w)²]) per segment with
  contribution breakdown. Assumes independent inputs; records depth as unmodeled.
- **Benchmark:** `road validation benchmark` compares against 6 published
  musical road installations (Hokkaido, Lancaster, Anyang, Jingxin, Willem,
  plus one more). Tolerances from literature. Speed matching within 20%.
- **FEM Export:** `road validation fem-export` emits ABAQUS/ANSYS/JSON packets
  for each segment with material properties, geometry, and assumptions.
  Banner: "EXPORT ADAPTER ONLY — does not run simulations or validate results."
- **Report:** `road validation report` generates Markdown with all sections,
  safety banner on every page, and conclusions/next-steps checklist.

## F13. Research instruments for physical validation
- **Acceptance:** research/ contains a measurement protocol, a sweep plan
  generator, an analysis harness that consumes measurement data and produces
  a comparison table with uncertainty bands, and templates for the calibration
  report and the validation verdict. The sweep plan generator runs against any
  project.json and produces a CSV of test geometries with a stated rationale for
  each parameter's value. The analysis harness accepts a measurement CSV and
  produces a report whose closing line is one of "consistent", "inconsistent",
  or "inconclusive" — never "validated".
- **Non-acceptance:** no data is fabricated. No sweep plan claims to be a
  validation plan. No verdict uses the word "validated". No analysis harness
  asserts a verdict automatically; the verdict is a human decision recorded
  in the template.

## F12. DXF export (proposal-only)
- **Acceptance:** `road export <project.json> --format dxf
  --acknowledgment <path>` writes a DXF containing only LINE
  and TEXT entities, all on layers whose names begin with
  "PROPOSAL_", with the safety banner on the "PROPOSAL" layer.
  The command fails with ConfirmationRequiredError if the
  acknowledgment is missing or mismatched. The command fails
  with ReproducibilityError if reproduce() does not match.
- **Non-acceptance:** no DWG. No DXF without acknowledgment.
  No DXF entity on a layer not prefixed by "PROPOSAL_". No
  suppression of the banner. No `--yes` or `--force` shortcut
  that bypasses any of the four conditions.