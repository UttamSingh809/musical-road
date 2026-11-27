# SECURITY.md — Safety and Security Boundaries

## 1. Physical safety boundary
This software produces **theoretical proposals**. It is not a construction
specification, does not certify safety, and does not authorize testing on
public roads. Every exported artifact must carry:

> Theoretical proposal — not a construction specification. Requires
> professional civil, traffic, acoustics, and safety engineering review,
> authority approval, and controlled validation.

Real-road implementation requires qualified professionals and applicable
standards (local road authority, pavement engineering codes, traffic
safety review).

## 2. What the agent must never do
- Remove, soften, or localize-away the safety banner.
- Emit DXF, DWG, or any CAD-native construction format in v1.
- Claim transcription correctness without the human-review gate.
- Produce a layout that violates a hard constraint.
- Silently clamp, abs, or max(0, ...) a physics value to make it pass.
- Write to `data/` from code.
- Commit `CLAUDE.local.md` or any file containing local paths.

## 3. Secrets
- No secrets are required at runtime.
- Never commit API keys, tokens, or local file paths.
- If a future feature needs credentials, use environment variables and
  document them in this file before implementation.

## 4. Files the agent must not read or modify without explicit instruction
- `data/**` (gitignored local audio).
- `CLAUDE.local.md`.
- Any `.env*` file.
- `examples/reference_project.json` (golden hash).

## 5. Dependency policy
- Pin all dependencies in `uv.lock`. Commit the lockfile.
- Prefer well-maintained libraries with permissive licenses.
- No dependency may perform network calls at import time.
- Run `uv run pip-audit` in CI; fail on high-severity advisories.

## 6. Reproducibility as security
A reproducible pipeline is an auditable pipeline. Every output must be
regenerable from its project file and input hash. `road reproduce` is the
enforcement mechanism.