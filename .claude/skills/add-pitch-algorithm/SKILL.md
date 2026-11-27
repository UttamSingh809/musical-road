---
name: add-pitch-algorithm
description: Add and benchmark a new fundamental-frequency estimator alongside pYIN, preserving the human-confirmation gate. Use when exploring transcription quality improvements.
---

# Add a Pitch Algorithm

## Preconditions
- The algorithm has a maintained library implementation (no from-scratch DSP).
- The human has approved the addition to the benchmark suite.

## Steps
1. Create `transcribe/estimators/<name>.py` exposing:
   `estimate(frames: np.ndarray, sr: int) -> PitchTrack`.
2. `PitchTrack` carries `f0_hz`, `voiced_flag`, `voiced_prob`, `frame_times_s`.
3. Register the estimator in `transcribe/registry.py` behind a name string.
4. Add a CLI flag: `road transcribe --estimator <name>` (default `pyin`).
5. Add fixtures: sine 440 Hz, harmonic-rich with non-fundamental peak,
   vibrato tone, and one short real recording.
6. Write `tests/transcribe/test_<name>.py` that reports, on the fixtures:
   - octave-error rate,
   - missed-note rate,
   - false-note rate,
   - median absolute F0 error in cents.
7. Add the results to `docs/transcription-benchmark.md` as a table row.
8. Confirm the human-review gate still applies — the new estimator must
   not bypass `road transcribe --review`.

## Verification
- All benchmarks run and results are recorded.
- The review gate is intact (a test asserts it).
- No estimator writes to `data/`.