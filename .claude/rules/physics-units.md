---
description: Physics and dimensional-analysis rules
globs: ["src/audio_musical_road/physics/**", "tests/physics/**", "docs/physics-derivation.md"]
---

# Physics & Units Rules

## Invariants
- SI units only: metres, seconds, hertz, kilograms.
- Every quantity variable carries a unit suffix: `_m`, `_s`, `_hz`, `_m_s`.
- No bare floats with physical meaning. No `speed`; use `speed_m_s`.
- The calibration factor is dimensionless and named `calibration_factor`.

## Core equations (frozen unless a doc update is approved)
- Forward:   `frequency_hz = calibration_factor * speed_m_s / (spacing_m + width_m)`
- Inverse:   `spacing_m = calibration_factor * speed_m_s / frequency_hz - width_m`
- Duration:  `length_m = speed_m_s * duration_s`

## Required checks in every physics function
1. Assert inputs are finite and positive where physically required.
2. After computing `spacing_m`, assert `spacing_m > 0.0`; if not, raise
   `InfeasibleFrequencyError(frequency_hz, speed_m_s, width_m)`.
3. Return values in SI; document the return unit in the docstring.
4. Include a docstring line: `Raises: InfeasibleFrequencyError` where applicable.

## Required tests for every physics function
- A dimensional test (via `tests/physics/test_dimensions.py`).
- A round-trip property test: `spacing_to_frequency(frequency_to_spacing(f)) ≈ f`.
- A monotonicity test: doubling `speed_m_s` at constant `spacing_m + width_m`
  doubles `frequency_hz`.
- An infeasibility test: `frequency_hz` so high that `spacing_m <= 0` raises.

## Forbidden
- `math.isclose` without an explicit `rel_tol` and `abs_tol`.
- Clamping, `max(0, ...)`, or `abs()` to "fix" negative spacing.
- Inline unit conversion (e.g., `* 3.6`). Use `physics/units.py` helpers.
- Importing `librosa` or any audio library into `physics/`.