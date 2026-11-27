# tests/ — test conventions

Inherits the root AGENTS.md and `.claude/rules/testing.md`. Additional:

## Layout
- `tests/physics/`, `tests/geometry/`, `tests/constraints/`,
  `tests/ingest/`, `tests/transcribe/`, `tests/export/`, `tests/project/`.
- `tests/fixtures/` holds all input fixtures. Never generate fixtures
  at import time; commit them.

## Naming
- `test_<behavior>_<condition>` — e.g. `test_spacing_raises_when_infeasible`.
- Parametrized tables use `ids=` so failures are readable.

## Forbidden
- Network calls, time-dependent assertions, unseeded randomness.
- Editing golden files to make tests pass. Stop and report.
- Testing private functions; test behavior through public APIs.