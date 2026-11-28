# Release Checklist

**Theoretical proposal — not a construction specification. Requires professional civil, traffic, acoustics, and safety engineering review.**

Pre-release verification steps for Audio-to-Musical-Road Engineering System.

## Version Bump

- [ ] Update `pyproject.toml` version
- [ ] Update `src/audio_musical_road/__init__.py` `__version__`
- [ ] Update `CHANGELOG.md` with new version section
- [ ] Commit version bump: `chore: release vX.Y.Z`

## Code Quality

- [ ] `make lint` passes (ruff check)
- [ ] `make format-check` passes (ruff format --check)
- [ ] `make typecheck` passes (basedpyright src)
- [ ] No new type errors introduced

## Testing

- [ ] `make test` passes (all tests)
- [ ] `make test-fast` passes (fast tests)
- [ ] `make reproduce` passes (reference project reproduces exactly)
- [ ] All guard tests pass:
  - [ ] `test_no_untyped_exceptions.py`
  - [ ] `test_no_unnegated_validation_claim.py`
  - [ ] `test_safety_boundary_architectural.py`
  - [ ] `test_error_formatting.py`
  - [ ] `test_doctor.py`

## Documentation

- [ ] `README.md` updated
- [ ] `docs/onboarding.md` accurate
- [ ] `docs/error-catalog.md` complete
- [ ] `docs/constraint-rules.md` includes stability policy
- [ ] `docs/release-checklist.md` (this file) updated
- [ ] `CHANGELOG.md` has new version entry with:
  - [ ] Added features
  - [ ] Changed behavior
  - [ ] Deprecated items
  - [ ] Removed items
  - [ ] Fixed bugs
  - [ ] Security fixes

## Safety Boundary Verification

- [ ] All user-facing outputs contain safety banner
- [ ] No text authorizes public-road installation
- [ ] No CAD export capabilities (DXF, DWG, STEP, etc.)
- [ ] No subprocess calls in export modules
- [ ] No `--skip-confirmation` or similar flags
- [ ] Transcription requires explicit confirmation
- [ ] `road doctor` exits with code 4 on failure

## Reproducibility

- [ ] `road reproduce examples/reference_project.json` succeeds
- [ ] `tests/fixtures/reference_chainage.sha256` matches
- [ ] Deterministic builds: same inputs → same outputs

## Security

- [ ] `make security` passes (pip-audit --desc)
- [ ] No new vulnerabilities in dependencies
- [ ] Dependencies pinned in `uv.lock`

## Docker

- [ ] `make docker-build` succeeds
- [ ] `make docker-test` runs `--help` successfully
- [ ] Multi-stage build works (builder + runtime)
- [ ] Non-root user in runtime image

## CI/CD

- [ ] GitHub Actions workflow passes
- [ ] Matrix tests pass (Python 3.11, 3.12)
- [ ] Lint, typecheck, test jobs pass
- [ ] Docker build job passes
- [ ] Security audit job passes

## Release Artifacts

- [ ] Git tag created: `vX.Y.Z`
- [ ] GitHub Release created with:
  - [ ] Changelog excerpt
  - [ ] Installation instructions
  - [ ] Safety banner reminder
- [ ] Docker image tagged and pushed (if applicable)
- [ ] PyPI publish (if applicable)

## Post-Release

- [ ] Update `TASKS.md` with completed milestone
- [ ] Archive release notes
- [ ] Communicate to stakeholders
- [ ] Monitor for issues

## Rollback Criteria

If any of the following occur post-release:
- [ ] Reproducibility failure in reference project
- [ ] Safety banner missing from any output
- [ ] Critical security vulnerability
- [ ] Data loss or corruption

→ Immediate rollback to previous version