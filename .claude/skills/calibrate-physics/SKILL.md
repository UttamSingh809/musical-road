---
name: calibrate-physics
description: Update the dimensionless calibration factor k from measured or simulated data, with provenance recorded in the project file and the calibration log. Use only when the human supplies validated measurements.
---

# Calibrate Physics

## Preconditions
- Human provides a dataset: target speed, groove width, clear spacing,
  and measured or simulated peak excitation frequency.
- The dataset source is documented (paper, lab, or field measurement).
- The dataset is placed in `data/calibration/<source>.csv` (gitignored).

## Steps
1. Validate the dataset schema: `speed_m_s, width_m, spacing_m, measured_frequency_hz, source`.
2. For each row, compute `k_row = measured_frequency_hz * (spacing_m + width_m) / speed_m_s`.
3. Report `k` statistics: mean, std, min, max, n. Do not fit a curve yet.
4. If `std / mean > 0.10`, stop and report high dispersion — the model
   may not be adequate for this dataset.
5. Propose `calibration_factor = mean(k_row)` and present the evidence to the human.
6. On approval, update `calibration_factor` in
   `src/audio_musical_road/physics/calibration.py` default *and* add a
   YAML entry in `data/calibration/calibration_log.yaml` with date, source,
   n, mean, std, and approver.
7. Update `docs/physics-derivation.md` calibration section with the new value
   and its provenance.
8. Regenerate the reference project and update the golden hash **only with
   human approval**. Log the change in CHANGELOG.md under "Calibration".

## Verification
- `uv run pytest -q` passes.
- `road reproduce` passes against the new approved hash.
- `calibration_log.yaml` has a new dated entry.
- No calibration factor is applied without a matching log entry.