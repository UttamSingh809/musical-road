# AGENTS.md — Audio-to-Musical-Road Engineering System

Universal agent contract for Codex, Antigravity, and Claude Code v2.1+.
Read this before writing any code. If a rule conflicts with a prompt,
this file wins. Ask the human before violating any guardrail.

## What this project is
A deterministic software pipeline that converts a monophonic melody
(manually entered or transcribed from audio) into a chainage-indexed
road-groove layout for a declared vehicle speed. It predicts the
resulting excitation frequency, checks physical and manufacturability
constraints, optimizes infeasible melodies with explainable
transformations, and exports SVG, CSV, and a provenance-complete JSON
project file.

## Safety boundary (non-negotiable)
- The software emits *theoretical proposals*, never construction specs.
- Every user-facing output must include:
  "Theoretical proposal — not a construction specification. Requires
   professional civil, traffic, acoustics, and safety engineering review."
- Never generate content that authorizes public-road installation.
- Never remove, soften, or localize-away this banner.
- See SECURITY.md for the full boundary definition.

## Tech stack
- Python 3.11+, `uv` for dependency management (lockfile committed).
- `pydantic` v2 for all schemas and validation.
- `numpy`, `scipy` for numerics; `librosa` for audio + pYIN.
- `matplotlib` + `svgwrite` for SVG rendering.
- `typer` for CLI. `pytest` + `hypothesis` for tests.
- `ruff` for lint/format, `basedpyright` for type checking.
- No web framework in v1. No GPU dependencies. No cloud services.

## Repository layout
- `src/audio_musical_road/` — package source. See its own AGENTS.md.
- `tests/` — mirrors source tree. See its own AGENTS.md.
- `docs/` — derivation and schema references (read before physics work).
- `examples/` — reference melodies and audio fixtures.
- `data/` — gitignored; local raw audio only.

## Commands (run from repo root)
- Install:       `uv sync`
- Test:          `uv run pytest -q`
- Test (fast):   `uv run pytest -q -m "not slow"`
- Lint:          `uv run ruff check .`
- Format:        `uv run ruff format .`
- Typecheck:     `uv run basedpyright src`
- Run CLI:       `uv run road --help`
- Reproduce ref: `uv run road reproduce examples/reference_project.json`

All four of `pytest`, `ruff check`, `ruff format --check`, and
`basedpyright` must pass before you declare a task done.

## Core guardrails

### Units
- Internal computation is SI only: m, s, Hz, kg.
- Convert at the system boundary; never inside physics functions.
- Variable names carry unit suffixes: `speed_m_s`, `spacing_m`,
  `frequency_hz`, `duration_s`, `chainage_m`.
- Any function that accepts or returns a physical quantity must have a
  dimensional test. See `.claude/rules/physics-units.md`.

### Determinism
- The geometry engine must be pure and deterministic: same input
  bytes + same parameters + same model version → identical output hash.
- Never introduce randomness without an explicit seed in the project file.
- Never silently round. Round only at export, with documented precision.

### Physics
- The core equation is `f = v / (s + w)` (frequency, speed, clear
  spacing, groove width). Do not change it without updating
  `docs/physics-derivation.md` and the calibration factor semantics.
- `s` must be strictly positive. If `v/f <= w`, raise
  `InfeasibleFrequencyError`. Never clamp to zero.
- The calibration factor `k` defaults to 1.0 and is stored per project.

### Transcription
- Transcription output is *never* committed to the geometry pipeline
  without an explicit human confirmation step.
- Preserve `confidence`, `voicing_flag`, and `source` on every event.
- Never drop unvoiced frames silently; they may be rests.

### Errors
- Use typed exceptions from `audio_musical_road.errors`.
- Never raise bare `Exception` or return sentinel values like `-1`.
- Every error message states: what failed, the offending value, and
  the suggested remedy.

### Tests
- Physics and constraints require tests *before* implementation.
- New public functions require a dimensional test and a property test.
- See `.claude/rules/testing.md`.

## Where to find details
- System design:        ARCHITECTURE.md
- Feature acceptance:   SPEC.md
- Security boundary:    SECURITY.md
- Current milestones:   TASKS.md
- Physics derivation:   docs/physics-derivation.md
- Constraint rules:     docs/constraint-rules.md
- Project file schema:  docs/project-file-schema.md

## Path-scoped rules (load automatically when editing matching paths)
- `.claude/rules/physics-units.md`      → physics/**, tests/physics/**
- `.claude/rules/audio-processing.md`   → ingest/**, transcribe/**
- `.claude/rules/geometry-export.md`    → geometry/**, export/**
- `.claude/rules/python-conventions.md` → src/**
- `.claude/rules/testing.md`            → tests/**

## Repeatable workflows (invoke by name)
- `add-constraint-rule` — add a new hard/soft constraint with tests.
- `calibrate-physics`   — update the calibration factor from new data.
- `add-pitch-algorithm` — add and benchmark a new F0 estimator.
- `reproduce-project`   — verify a project file regenerates exactly.