# GEMINI.md — Antigravity project context

This file is optional (Antigravity also reads AGENTS.md) but pins the
project-specific behaviors Antigravity should honor.

## Project
Audio-to-Musical-Road Engineering System. Deterministic geometry
compiler for monophonic melodies → road-groove layouts. See AGENTS.md
for the full contract, guardrails, and safety boundary.

## Antigravity-specific behaviors
- Treat `docs/physics-derivation.md` as authoritative for the core
  equation `f = v / (s + w)`. Do not propose alternative models
  without updating that doc first.
- When generating code, prefer completing a single module end-to-end
  (implementation + tests + docstring with units) rather than
  scattering partial edits across modules.
- Run `uv run pytest -q -m "not slow"` after each module completion.
- Never write to `data/`. Never modify `examples/reference_project.json`
  without explicit approval.

## Safety
The proposal-not-specification banner is mandatory in every exported
artifact. See SECURITY.md.