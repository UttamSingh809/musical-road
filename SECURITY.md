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
- Emit DXF, DWG, or any CAD-native construction format
  except under the four conditions in docs/dxf-export.md:
  (1) mandatory PROPOSAL layer with the safety banner,
  (2) signed reviewer acknowledgment,
  (3) reproduce() must pass before export,
  (4) no export without --acknowledgment.
  DWG and every other CAD format remain forbidden.
  Only DXF is permitted, only under these conditions, and
  only via export/dxf.py.
- Claim transcription correctness without the human-review gate.
- Produce a layout that violates a hard constraint.
- Silently clamp, abs, or max(0, ...) a physics value to make it pass.
- Write to `data/` from code.
- Commit `CLAUDE.local.md` or any file containing local paths.

## 2.1 Why DXF is permitted under conditions

DXF is permitted as a **review medium** — a civil engineer can open it,
annotate it, and reject it. It is not a construction authority. The
PROPOSAL layer and the acknowledgment record are the concrete
distinctions from a construction specification:

- Every entity in the DXF is on a layer whose name begins with
  "PROPOSAL_", making it visually and programmatically obvious that
  the content is a proposal.
- The "PROPOSAL" layer contains the safety banner as a text entity.
- A signed reviewer acknowledgment (name, role, timestamp, project
  hash, banner hash) is required before export.
- The project must reproduce exactly before DXF export is allowed.
- There is no CLI flag to bypass any of these conditions.

DWG and every other CAD format remain forbidden because they lack
the open, text-based structure that makes the PROPOSAL layer
enforceable.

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