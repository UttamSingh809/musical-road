@AGENTS.md

# CLAUDE.md — Claude Code overrides

The imported AGENTS.md is the source of truth for scope, safety, and
guardrails. The additions below are Claude-specific behaviors.

## Workflow
- Use plan mode for any change touching more than two files. Present
  the plan, wait for approval, then execute.
- Prefer targeted `Edit` over full-file `Write` for existing files.
- Before a physics or schema change, re-read the relevant doc in
  `docs/` and quote the line you are honoring in your plan.
- After any change to `physics/` or `constraints/`, run the full test
  suite and paste the summary into your final message.

## Context discipline
- Do not re-read large audio files. Use `examples/reference_melody.csv`
  and the synthetic-tone fixtures in `tests/fixtures/` for iteration.
- Do not load `data/` (gitignored local audio) unless the human
  explicitly points at a file path.
- When a rule in `.claude/rules/` applies, cite it by filename in your
  reasoning so the human can audit which rule you followed.

## Editing the physics core
- `physics/frequency.py` and `physics/duration.py` are **frozen** for
  exploratory edits. Any change requires:
  1. A failing test first (red).
  2. The minimal change to pass (green).
  3. A note in CHANGELOG.md under "Physics".
  4. Re-running `road reproduce examples/reference_project.json`.
- If the reproduce hash changes, stop and report — do not "fix" the
  golden file without human approval.

## Communication
- Report results as: what changed, which tests pass, which guards you
  verified, and what remains open. No praise, no filler.
- If you are uncertain about a physical assumption, say so and ask;
  do not guess and encode the guess into the model.

## Skills available
- `.claude/skills/add-constraint-rule/`
- `.claude/skills/calibrate-physics/`
- `.claude/skills/add-pitch-algorithm/`
- `.claude/skills/reproduce-project/`