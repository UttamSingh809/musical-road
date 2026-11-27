---
description: Testing standards
globs: ["tests/**"]
---

# Testing Rules

## Structure
- Tests mirror source: `tests/physics/test_frequency.py` etc.
- One behavior per test. Test names read as sentences:
  `test_spacing_is_positive_for_feasible_frequency`.
- Use `pytest.mark.parametrize` for tables of cases.
- Mark slow tests (`pytest.mark.slow`) — audio transcription benchmarks.

## Required categories
1. **Dimensional tests** — every physics function has one.
2. **Property tests** (`hypothesis`) — round-trip, monotonicity, positivity.
3. **Golden-file tests** — reference melody → chainage CSV → hash.
4. **Constraint tests** — each hard rule has a failing case and a passing case.
5. **Optimizer tests** — every transformation is asserted in the log.
5. **Reproducibility test** — `road reproduce examples/reference_project.json`
   exits 0 and the hash matches.

## Fixtures
- `tests/fixtures/reference_melody.csv` — 10 notes, one octave.
- `tests/fixtures/infeasible_melody.csv` — requires negative spacing.
- `tests/fixtures/over_budget_melody.csv` — exceeds 100 m budget.
- `tests/fixtures/tone_440.wav`, `tone_harmonic.wav`, `tone_vibrato.wav`.

## Forbidden
- Asserting on exact floating-point equality; use `pytest.approx` with
  explicit tolerances.
- Mocking the physics engine. Physics is tested against real numbers.
- Deleting or weakening a golden file to make a test pass. Stop and
  report instead.