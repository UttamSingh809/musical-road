# Measurement Protocol — Physical Validation Study

## Objective

This protocol is not a validation procedure. Test whether the model's
predicted frequency f = k*v/(s+w) matches the

frequency of the audible peak on a physical groove pattern, under conditions
the model assumes.

## Hypothesis

The model's prediction and the measured peak frequency are within the
combined uncertainty of the model and the measurement apparatus; i.e., the
|z-score| for each configuration is less than 2, and there is no systematic
bias across configurations.

## Null hypothesis

The model's prediction is not distinguished from measurement within
uncertainty; any observed difference is attributable to measurement noise
and model uncertainty.

## Independent variables

- **Speed (v):** Vehicle speed in m/s. Varied per sweep configuration.
- **Spacing (s):** Clear spacing between grooves in m. Varied per sweep configuration.
- **Width (w):** Groove width in m. Varied per sweep configuration.

**Depth is NOT an independent variable.** The first-order frequency model
f = k*v/(s+w) does not include depth. Depth is held constant at the project's
documented value and is explicitly unmodeled (see docs/physics-derivation.md
§"Depth: fixed range 3–5 mm (unmodeled in the first-order model)").

## Controlled variables

For each, a range the study treats as constant:

- **Tire type:** ONE tire must be used throughout the study. Name it explicitly
  in the record. Changing tires mid-study invalidates the data set.
- **Tire pressure:** Fixed at the manufacturer-recommended value.
- **Vehicle mass:** Fixed for the duration of the study.
- **Pavement material:** The fabricated surface material; treated as constant.
- **Ambient temperature:** Range recorded; study treats measurements within
  a single temperature range as constant.
- **Microphone distance and height:** Fixed during measurement; documented
  in the apparatus section.

## Uncontrolled variables

For each, a documented plan for noting it in the record:

- **Wind:** Record wind speed and direction at the start of each pass; if wind
  exceeds 5 m/s, note it and consider the pass compromised.
- **Road moisture:** Record whether the surface was dry or moist at the time of
  each pass; moisture may affect groove excitation.
- **Tire wear:** Document tire condition (new, aged) at study start; note any
  visible wear after the study.

## Measurement apparatus

- **Microphone model:** [Researcher to specify, e.g. GRAS 45CA or equivalent]
- **Calibration certificate:** [Certificate number and date, e.g. Cal-2026-001,
  calibrated 2026-01-15]
- **Sample rate:** ≥ 44.1 kHz (recommended ≥ 48 kHz for F0 estimation)
- **Mounting:** Microphone on tripod at 1.2 m height, 1 m lateral distance from
  road centerline, angled at 45° to the approach direction.
- **If an accelerometer is used:** Model [e.g. PCB Piezotronics 352C33], mounted
  affixed to the road surface at the groove location, with its own calibration
  certificate and mounting instructions.

## Test surface

The physical groove pattern the researcher will need to have fabricated. Reference
the sweep plan for the specific geometries. The project's software does NOT
fabricate the surface; the researcher does, at their own risk, under professional
supervision (cite SECURITY.md §1).

## The measurement procedure

Step-by-step. Each step is a single sentence:

1. Approach the test surface at the configured speed.
2. Position the microphone at the documented distance and height.
3. Record one pass and capture the audio signal.
4. Repeat step 3 for a total of N passes per configuration.
5. Order configurations: randomized blocked? (researcher's choice; document).
6. For each pass, identify the audible peak frequency using pYIN or equivalent.
7. Store each pass's data in a CSV with columns: config_id, pass_number,
   measured_peak_hz, ambient_temperature_c, notes.
8. After all passes, compute the median and IQR per config_id.

**Number of passes per configuration (N):** Default N = 3. Rationale: the
protocol's default is 3 passes; mean is fragile at n = 3, so the protocol
uses median. Researcher may choose more passes if desired.

## The stopping rule

How many passes per config are enough? Criterion: "three consecutive passes
with peak frequency within 1% of each other." If this criterion is met early,
the researcher may stop; if not, continue up to the budget of configurations.

## Data handling

- Measurements are named: `measurements_<YYYYMMDD>_<researcher_initials>.csv`
- Stored in the researcher's local directory, NOT in `data/` (gitignored).
- Each CSV file is hashed with sha256; the hash is recorded in the calibration
  report and the validation verdict.
- The research directory contains the *protocol*, not the data. Data files are
  the researcher's responsibility.

## Data ownership and consent

- Who owns the data: The researcher's institution/organization.
- Who can publish it: The researcher, with co-author credit to any co-
  researchers who contributed measurement data.
- Whether the acoustician's name appears in the calibration report: Yes, if
  the acoustician contributed to the measurement and consents to appearing.
- Data may not be published without the researcher's explicit written consent.

## Safety

An explicit paragraph restating SECURITY.md §1: The researcher is responsible
for the physical setup. The software provides predictions, not approvals. Real-
road implementation requires qualified professionals and applicable standards
(local road authority, pavement engineering codes, traffic safety review). The
 researcher must not install or test on public roads without proper authority
 approval and controlled validation under professional supervision.
