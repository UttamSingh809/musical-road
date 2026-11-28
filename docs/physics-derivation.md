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

## Sensitivity Analysis

### Analytical Derivatives

From $f = k \cdot v / (s + w)$, the first-order partial derivatives are:

$$\frac{\partial f}{\partial v} = \frac{k}{s + w}$$
$$\frac{\partial f}{\partial s} = -\frac{k \cdot v}{(s + w)^2}$$
$$\frac{\partial f}{\partial w} = -\frac{k \cdot v}{(s + w)^2}$$
$$\frac{\partial f}{\partial k} = \frac{v}{s + w}$$

### Percent Sensitivities (Elasticities)

The percent change in $f$ per percent change in each parameter:

$$\frac{\% \Delta f}{\% \Delta v} = \frac{\partial f}{\partial v} \cdot \frac{v}{f} = 1.0$$
$$\frac{\% \Delta f}{\% \Delta s} = \frac{\partial f}{\partial s} \cdot \frac{s}{f} = -\frac{s}{s + w}$$
$$\frac{\% \Delta f}{\% \Delta w} = \frac{\partial f}{\partial w} \cdot \frac{w}{f} = -\frac{w}{s + w}$$
$$\frac{\% \Delta f}{\% \Delta k} = \frac{\partial f}{\partial k} \cdot \frac{k}{f} = 1.0$$

### One-at-a-Time Sweeps

The validation module sweeps each parameter over a fractional range:
- Speed: ±10% (linear response, 1:1 elasticity)
- Width: ±10% (inverse, elasticity -w/(s+w))
- Spacing: ±10% (inverse, elasticity -s/(s+w))
- Depth: fixed range 3–5 mm (unmodeled in first-order equation)

Sensitivity ranking uses the metric $(f_{max} - f_{min}) / f_{nominal}$ over the sweep range.

## Uncertainty Propagation

### First-Order Variance (Independent Inputs)

Assuming independent uncertainties in $v, k, s, w$:

$$\left(\frac{\sigma_f}{f}\right)^2 = \left(\frac{\sigma_v}{v}\right)^2 + \left(\frac{\sigma_k}{k}\right)^2 + \frac{(\sigma_s + \sigma_w)^2}{(s + w)^2}$$

The clear spacing and groove width appear additively in the denominator, so their standard uncertainties add linearly before squaring.

### Contribution Breakdown

Each input's contribution to the total relative variance:

$$C_v = \frac{(\sigma_v/v)^2}{(\sigma_f/f)^2}, \quad
C_k = \frac{(\sigma_k/k)^2}{(\sigma_f/f)^2}, \quad
C_{s+w} = \frac{((\sigma_s + \sigma_w)/(s+w))^2}{(\sigma_f/f)^2}$$

The spacing+width contribution is split proportionally to $\sigma_s : \sigma_w$.

### Assumptions & Limitations

- First-order Taylor approximation; ignores curvature and interactions.
- Independence assumed; no correlation modeled.
- Depth uncertainty is recorded but unmodeled (does not enter frequency equation).
- Calibration factor $k$ often treated as exact ($\sigma_k = 0$).
- Real tire-pavement contact is distributed, not a point impulse.
- Temperature, moisture, and tire wear effects not included.
- **Theoretical proposal — not a construction specification.**