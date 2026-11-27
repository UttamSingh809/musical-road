---
name: add-constraint-rule
description: Add a new hard or soft constraint to the layout checker, with tests, documentation, and a golden-file update. Use when the human asks to enforce a new physical, manufacturability, or safety limit.
---

# Add a Constraint Rule

## Preconditions
- The human has stated the rule, its source (published optimum, grooving
  tolerance, or project decision), and whether it is hard or soft.
- `docs/constraint-rules.md` exists and is readable.

## Steps
1. Read `docs/constraint-rules.md` and the existing `constraints/checker.py`.
2. Add a new rule function following the existing signature:
   `def check_<name>(layout: Layout) -> ConstraintResult`.
3. Return `Pass`, `Warn(reason)`, or `Fail(reason, offending_value)`.
   Never raise for a constraint violation; raise only for programmer error.
4. Register the rule in the `RULES` list in deterministic order.
5. Add a docstring stating the source and rationale.
6. Write two tests in `tests/constraints/test_checker.py`:
   - one passing case,
   - one failing case with the exact expected message substring.
7. If the rule is hard, add a fixture that violates it and assert the
   compiler raises `ConstraintViolationError`.
8. Append the rule to `docs/constraint-rules.md` in the table.
9. Run `uv run pytest -q` and `uv run road reproduce examples/reference_project.json`.
10. If the reproduce hash changed, stop and report — do not update the
    golden hash without human approval.

## Verification
- All tests pass.
- Reproduce hash unchanged (or approved change logged).
- `docs/constraint-rules.md` table updated.
- No bare exceptions raised from the rule function.