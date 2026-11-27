# Physics Derivation

## Core Equation

The fundamental frequency produced by a vehicle traversing periodic grooves is:

$$f = \frac{v}{s + w} \cdot k$$

Where:
- $f$ = excitation frequency [Hz]
- $v$ = vehicle speed [m/s]
- $s$ = clear spacing between grooves [m] (distance from trailing edge of one groove to leading edge of the next)
- $w$ = groove width [m]
- $k$ = dimensionless calibration factor (default 1.0)

## Derivation

A vehicle tire strikes groove leading edges at a rate determined by the time to travel one pitch distance $p = s + w$. The time between strikes is:

$$t = \frac{p}{v} = \frac{s + w}{v}$$

The fundamental frequency is the inverse:

$$f = \frac{1}{t} = \frac{v}{s + w}$$

Real-world effects (tire deformation, road surface compliance, groove edge radius) introduce a systematic scaling captured by $k$. Empirical calibration from literature suggests $k \in [0.95, 1.05]$ for typical pavement-tire systems.

## Inverse: Spacing from Target Frequency

$$s = \frac{k \cdot v}{f} - w$$

**Physical constraint:** $s > 0 \implies f < \frac{k \cdot v}{w}$

If the requested frequency violates this, `InfeasibleFrequencyError` is raised.

## Note Duration to Length

For a note of duration $d$ [s] at speed $v$ [m/s]:

$$\text{length} = v \cdot d$$

The number of complete grooves in that length:

$$N = \left\lfloor \frac{\text{length}}{p} \right\rfloor = \left\lfloor \frac{v \cdot d}{s + w} \right\rfloor$$

A note with $N = 0$ cannot produce the target frequency and raises `NoteTooShortError`.

## Calibration Factor Provenance

| Version | Date | Source | n | mean k | std k | Approver |
|---------|------|--------|---|--------|-------|----------|
| 0.1 | — | default | — | 1.000 | — | — |

All calibration updates must be logged in `data/calibration/calibration_log.yaml` and reflected in this table.