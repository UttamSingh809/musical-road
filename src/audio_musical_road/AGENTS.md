# src/audio_musical_road — package conventions

Inherits the root AGENTS.md. Additional rules for this package:

## Module boundaries (do not cross without a reason in the PR)
- `physics/` must not import from `ingest/`, `transcribe/`, or `export/`.
- `ingest/` and `transcribe/` must not import from `physics/` or `geometry/`.
- `geometry/` may import `physics/`.
- `constraints/` may import `physics/` and `geometry/`.
- `export/` may import `geometry/`, `constraints/`, and `project/`.
- `cli/` may import anything; nothing may import `cli/`.

## Data flow
`ingest` → `transcribe` → `melody` → `physics` → `geometry` →
`constraints` → `export` → `project`. Each stage returns a typed object;
no stage mutates the previous stage's output.

## Determinism
- `physics/`, `geometry/`, `constraints/`, `export/` are pure and deterministic.
- `ingest/` and `transcribe/` may read files and use libraries, but must
  return the same typed output for the same input bytes.

## Frozen modules
- `physics/frequency.py` and `physics/duration.py` require a red-green test
  cycle and a CHANGELOG entry for any change. See CLAUDE.md.