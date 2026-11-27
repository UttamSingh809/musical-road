---
name: reproduce-project
description: Verify that a project file plus its recorded input regenerate an identical geometry output hash. Use after any physics, geometry, or export change.
---

# Reproduce Project

## Steps
1. Run `uv run road reproduce <project.json>`.
2. The command must:
   - Re-hash the recorded input (audio or melody CSV) and compare to
     `input_hash`.
   - Re-run the pipeline with the recorded parameters and model version.
   - Compare the new geometry CSV hash to `output_geometry_hash`.
3. On success, exit 0 with "reproduced exactly".
4. On mismatch, exit 1 with a structured diff:
   - which hash changed,
   - which parameter or model version differs,
   - the first 5 differing CSV rows.
5. If the change is intentional (approved physics update), update the
   project file hash **only with human approval** and log it in CHANGELOG.md.

## Verification
- `examples/reference_project.json` reproduces exactly on a clean checkout.
- The test `tests/test_reproducibility.py::test_reference_project` passes.
- No hash is updated silently.