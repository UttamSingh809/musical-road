---
description: Python code conventions
globs: ["src/**"]
---

# Python Conventions

## Style
- Line length 100. `ruff format` is authoritative.
- Full type hints on all public functions and methods.
- Use `from __future__ import annotations` at the top of every module.
- Prefer `dataclasses(frozen=True)` or `pydantic.BaseModel` for data.
- No mutable default arguments. No `*args`/`**kwargs` without a reason.

## Naming
- Modules: lowercase, one concept (`frequency.py`, `duration.py`).
- Functions: verb-first (`compute_spacing_m`, `render_layout_svg`).
- Booleans: `is_`, `has_`, `should_` prefixes.
- Exceptions: `*Error` suffix, defined in `errors.py`.

## Imports
- Standard library, then third-party, then local, separated by blank lines.
- Never import from `physics` into `ingest` or `transcribe`.
- Never import `librosa` at module top-level in a core physics module.

## Errors
- Raise from `audio_musical_road.errors`. Never bare `Exception`.
- Error messages: `f"<what failed>: <value> — <remedy>"`.
- No `print()` in library code; use `logging` with module-level logger.

## Docstrings
- Google style. Every public function states units in Args and Returns.
- Physics functions state the equation and its dimensional justification.