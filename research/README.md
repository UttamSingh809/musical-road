# Research — Instruments for Physical Validation

## 1. What this directory is

This directory contains **instruments for a measurement study**, not a study
result. It provides the decision-support tools a human acoustician or civil
engineer needs to design, execute, and document a physical validation study of
the model's frequency predictions.

The model's core equation is `f = k * v / (s + w)`. This study tests whether
the model's predicted frequency matches the frequency of the audible peak on a
physical groove pattern, under conditions the model assumes.

## 2. What is NOT here

- No measurement data. The `data/` directory is gitignored; no measurement
  results are committed here.
- No validation claim. No file in this directory asserts that the model has
  been "validated" against physical measurement.
- No fabricated numbers. Every template uses placeholders the researcher fills
  in.
- No CLI integration. The analysis harness runs from a Python script or
  notebook, not from `road`.

## 3. The three deliverables the researcher must produce

| Deliverable | Description |
|---|---|
| **Measurement data** | Recorded measurements from the physical setup, stored per the data handling protocol. |
| **Calibration report** | Fills in `research/calibration_report_template.md` if the verdict is "inconsistent" and a calibration revision is warranted. |
| **Validation verdict** | Fills in `research/validation_verdict_template.md` to record the study's verdict. |

## 4. Safety banner

Every artifact in this directory must carry the following safety banner:

```
Theoretical proposal — not a construction specification. Requires
professional civil, traffic, acoustics, and safety engineering review.
```

## 5. Handbook chapters

This study is framed by the following handbook chapters:
- Chapter 24: Physics derivation (docs/physics-derivation.md)
- Chapter 25: Constraint rules (docs/constraint-rules.md)

The software provides predictions; the researcher decides the measurement
setup, stopping rule, and verdict. The agent's job is to prepare the
decision-support tools so the researcher does not have to invent them under
deadline pressure.
