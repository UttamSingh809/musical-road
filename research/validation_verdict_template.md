# Validation Verdict Template

A blank template the researcher fills in to record the study's verdict.
Sections the researcher does not edit are marked with [DO NOT EDIT].

## 1. Study identifier, dates, personnel
- **Study ID:** [unique identifier, e.g. vmYYYYMMDD]
- **Start date:** [YYYY-MM-DD]
- **End date:** [YYYY-MM-DD]
- **Researcher:** [name, role/institution]
- **Reviewer:** [name, role/independent engineer or acoustician]

## 2. Protocol reference (with the sha256 of the protocol at the time of the study)
- **Protocol file:** research/measurement_protocol.md
- **Protocol sha256:** [sha256 hash of the protocol as-of the study start]

## 3. Data reference (with the sha256 of the measurement archive)
- **Measurement CSV:** [file path, e.g. measurements_vm20261211.csv]
- **Measurement sha256:** [sha256 hash of the measurement CSV]

## 4. Analysis reference (with the sha256 of the report)
- **Comparison report:** research/reports/<date>-comparison.md
- **Report sha256:** [sha256 hash of the comparison report]

## 5. The verdict
One of exactly three words: "consistent", "inconsistent", "inconclusive".
No other wording permitted in this field.

**Verdict:** [consistent / inconsistent / inconclusive]

## 6. The conditions under which the verdict applies (tire, vehicle, surface, temperature range)
- **Tire type:** [name and specification]
- **Vehicle mass:** [value]
- **Pavement material:** [description]
- **Temperature range:** [min °C, max °C]
- **Approach speed(s):** [value(s) m/s or km/h]
- **Groove parameters:** spacing, width, depth as fabricated

## 7. The conditions under which it does not apply
- [List conditions outside the verified range, e.g. different tire, different
  speed range, different temperature, different pavement material.]

## 8. What the verdict does NOT mean
[DO NOT EDIT THIS SECTION. It is a template-provided paragraph the researcher
does not edit.]

This study compared model predictions to physical measurements under the
stated conditions. It does not certify any road, any groove design, or any
vehicle. Any physical implementation requires professional engineering
review, applicable standards, authority approval, and controlled validation.
See SECURITY.md §1.

## 9. Researcher signature and date
- **Researcher name:** _________________________________
- **Date:** ______________________

## 10. Independent Reviewer signature and date
- **Reviewer name:** _________________________________
  *[The reviewer must be a qualified engineer or acoustician, not the researcher]*
- **Date:** ______________________

The verdict template is signed once per study. If the study is repeated under
different conditions, a new verdict is written; the old one stays in the record.
