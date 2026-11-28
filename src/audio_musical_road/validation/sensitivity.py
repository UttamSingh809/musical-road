from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from audio_musical_road.errors import UnitMismatchError
from audio_musical_road.physics.frequency import spacing_to_frequency


@dataclass(frozen=True)
class AnalyticalSensitivity:
    """Analytical partial derivatives of f = k*v/(s+w)."""

    df_dv: float  # ∂f/∂v = k/(s+w)
    df_ds: float  # ∂f/∂s = -k*v/(s+w)^2
    df_dw: float  # ∂f/∂w = -k*v/(s+w)^2
    df_dk: float  # ∂f/∂k = v/(s+w)
    percent_df_dv: float  # (∂f/∂v) * v / f = 1.0 (linear)
    percent_df_ds: float  # (∂f/∂s) * s / f = -s/(s+w)
    percent_df_dw: float  # (∂f/∂w) * w / f = -w/(s+w)
    percent_df_dk: float  # (∂f/∂k) * k / f = 1.0 (linear)


@dataclass(frozen=True)
class SensitivitySweep:
    """Result of a one-at-a-time parameter sweep."""

    parameter: Literal["speed", "width", "depth", "spacing"]
    values: tuple[float, ...]
    predicted_frequencies_hz: tuple[float, ...]
    parameter_unit: str


@dataclass(frozen=True)
class SensitivityResult:
    """Aggregated sensitivity results with rankings and interpretations."""

    sweeps: tuple[SensitivitySweep, ...]
    rankings: tuple[tuple[str, float], ...]
    interpretations: dict[str, str]
    analytical: AnalyticalSensitivity | None = None


# Constants for default sweep ranges
DEFAULT_DELTA_FRACTION: float = 0.10
DEFAULT_N_POINTS: int = 11
SPEED_SWEEP_FRACTION: float = 0.10
WIDTH_SWEEP_FRACTION: float = 0.25
SPACING_SWEEP_FRACTION: float = 0.25
DEPTH_SWEEP_RANGE_M: tuple[float, float] = (0.003, 0.005)


def _validate_positive_finite(value: float, quantity: str) -> None:
    """Validate that a value is positive and finite."""
    import math

    if not math.isfinite(value) or value <= 0:
        raise UnitMismatchError(quantity, "positive finite", str(value))


def sweep_speed(
    base_speed_m_s: float,
    base_spacing_m: float,
    base_width_m: float,
    base_calibration: float,
    delta_fraction: float = SPEED_SWEEP_FRACTION,
    n_points: int = DEFAULT_N_POINTS,
) -> SensitivitySweep:
    """Sweep vehicle speed while holding spacing and width constant.

    Args:
        base_speed_m_s: Base vehicle speed in m/s.
        base_spacing_m: Clear spacing between grooves in m.
        base_width_m: Groove width in m.
        base_calibration: Dimensionless calibration factor k.
        delta_fraction: Fractional sweep range (±delta_fraction).
        n_points: Number of points in the sweep.

    Returns:
        SensitivitySweep with speed values and predicted frequencies.

    Raises:
        UnitMismatchError: If any input is non-finite or non-positive.
    """
    _validate_positive_finite(base_speed_m_s, "base_speed_m_s")
    _validate_positive_finite(base_spacing_m, "base_spacing_m")
    _validate_positive_finite(base_width_m, "base_width_m")
    _validate_positive_finite(base_calibration, "base_calibration")

    if not (0 < delta_fraction < 1):
        raise ValueError("delta_fraction must be in (0, 1)")

    # Generate linearly spaced speed values
    min_speed = base_speed_m_s * (1 - delta_fraction)
    max_speed = base_speed_m_s * (1 + delta_fraction)
    speeds = tuple(
        min_speed + (max_speed - min_speed) * i / (n_points - 1) for i in range(n_points)
    )

    # Compute frequency for each speed using held-constant spacing and width
    frequencies = tuple(
        spacing_to_frequency(
            spacing_m=base_spacing_m,
            groove_width_m=base_width_m,
            speed_m_s=speed,
            calibration_factor=base_calibration,
        )
        for speed in speeds
    )

    return SensitivitySweep(
        parameter="speed",
        values=speeds,
        predicted_frequencies_hz=frequencies,
        parameter_unit="m/s",
    )


def sweep_width(
    base_speed_m_s: float,
    base_spacing_m: float,
    base_width_m: float,
    base_calibration: float,
    delta_fraction: float = WIDTH_SWEEP_FRACTION,
    n_points: int = DEFAULT_N_POINTS,
) -> SensitivitySweep:
    """Sweep groove width while holding speed and spacing constant.

    Args:
        base_speed_m_s: Base vehicle speed in m/s.
        base_spacing_m: Clear spacing between grooves in m.
        base_width_m: Base groove width in m.
        base_calibration: Dimensionless calibration factor k.
        delta_fraction: Fractional sweep range (±delta_fraction).
        n_points: Number of points in the sweep.

    Returns:
        SensitivitySweep with width values and predicted frequencies.

    Raises:
        UnitMismatchError: If any input is non-finite or non-positive.
    """
    _validate_positive_finite(base_speed_m_s, "base_speed_m_s")
    _validate_positive_finite(base_spacing_m, "base_spacing_m")
    _validate_positive_finite(base_width_m, "base_width_m")
    _validate_positive_finite(base_calibration, "base_calibration")

    if not (0 < delta_fraction < 1):
        raise ValueError("delta_fraction must be in (0, 1)")

    min_width = base_width_m * (1 - delta_fraction)
    max_width = base_width_m * (1 + delta_fraction)
    widths = tuple(
        min_width + (max_width - min_width) * i / (n_points - 1) for i in range(n_points)
    )

    frequencies = tuple(
        spacing_to_frequency(
            spacing_m=base_spacing_m,
            groove_width_m=width,
            speed_m_s=base_speed_m_s,
            calibration_factor=base_calibration,
        )
        for width in widths
    )

    return SensitivitySweep(
        parameter="width",
        values=widths,
        predicted_frequencies_hz=frequencies,
        parameter_unit="m",
    )


def sweep_spacing(
    base_speed_m_s: float,
    base_spacing_m: float,
    base_width_m: float,
    base_calibration: float,
    delta_fraction: float = SPACING_SWEEP_FRACTION,
    n_points: int = DEFAULT_N_POINTS,
) -> SensitivitySweep:
    """Sweep clear spacing while holding speed and width constant.

    Args:
        base_speed_m_s: Base vehicle speed in m/s.
        base_spacing_m: Base clear spacing in m.
        base_width_m: Groove width in m.
        base_calibration: Dimensionless calibration factor k.
        delta_fraction: Fractional sweep range (±delta_fraction).
        n_points: Number of points in the sweep.

    Returns:
        SensitivitySweep with spacing values and predicted frequencies.

    Raises:
        UnitMismatchError: If any input is non-finite or non-positive.
    """
    _validate_positive_finite(base_speed_m_s, "base_speed_m_s")
    _validate_positive_finite(base_spacing_m, "base_spacing_m")
    _validate_positive_finite(base_width_m, "base_width_m")
    _validate_positive_finite(base_calibration, "base_calibration")

    if not (0 < delta_fraction < 1):
        raise ValueError("delta_fraction must be in (0, 1)")

    min_spacing = base_spacing_m * (1 - delta_fraction)
    max_spacing = base_spacing_m * (1 + delta_fraction)
    spacings = tuple(
        min_spacing + (max_spacing - min_spacing) * i / (n_points - 1) for i in range(n_points)
    )

    frequencies = tuple(
        spacing_to_frequency(
            spacing_m=spacing,
            groove_width_m=base_width_m,
            speed_m_s=base_speed_m_s,
            calibration_factor=base_calibration,
        )
        for spacing in spacings
    )

    return SensitivitySweep(
        parameter="spacing",
        values=spacings,
        predicted_frequencies_hz=frequencies,
        parameter_unit="m",
    )


def sweep_depth(
    base_speed_m_s: float,
    base_spacing_m: float,
    base_width_m: float,
    base_calibration: float,
    depth_range_m: tuple[float, float] = DEPTH_SWEEP_RANGE_M,
    n_points: int = DEFAULT_N_POINTS,
) -> SensitivitySweep:
    """Sweep groove depth while holding speed, spacing, and width constant.

    Depth does not enter the first-order frequency model (f = k*v/(s+w)).
    This sweep documents that explicitly, so the reader can see the
    model's scope. The predicted frequencies are constant across depth.

    Args:
        base_speed_m_s: Base vehicle speed in m/s.
        base_spacing_m: Clear spacing between grooves in m.
        base_width_m: Groove width in m.
        base_calibration: Dimensionless calibration factor k.
        depth_range_m: (min_depth, max_depth) range in metres.
        n_points: Number of points in the sweep.

    Returns:
        SensitivitySweep with depth values and constant predicted frequencies.

    Raises:
        UnitMismatchError: If any input is non-finite or non-positive.
    """
    _validate_positive_finite(base_speed_m_s, "base_speed_m_s")
    _validate_positive_finite(base_spacing_m, "base_spacing_m")
    _validate_positive_finite(base_width_m, "base_width_m")
    _validate_positive_finite(base_calibration, "base_calibration")

    min_depth, max_depth = depth_range_m
    _validate_positive_finite(min_depth, "min_depth")
    _validate_positive_finite(max_depth, "max_depth")

    if min_depth >= max_depth:
        raise ValueError("min_depth must be less than max_depth")

    depths = tuple(
        min_depth + (max_depth - min_depth) * i / (n_points - 1) for i in range(n_points)
    )

    # Depth does not affect frequency in the first-order model
    f_nominal = spacing_to_frequency(
        spacing_m=base_spacing_m,
        groove_width_m=base_width_m,
        speed_m_s=base_speed_m_s,
        calibration_factor=base_calibration,
    )
    frequencies = (f_nominal,) * n_points

    return SensitivitySweep(
        parameter="depth",
        values=depths,
        predicted_frequencies_hz=frequencies,
        parameter_unit="m",
    )


def compute_rankings(sweeps: tuple[SensitivitySweep, ...]) -> tuple[tuple[str, float], ...]:
    """Compute sensitivity rankings from sweeps.

    The metric is (max(f) - min(f)) / f_nominal over the swept range,
    where f_nominal is the frequency at the middle sweep point.

    Args:
        sweeps: Tuple of SensitivitySweep objects.

    Returns:
        Tuple of (parameter_name, metric) sorted descending by metric.
        Deterministic tie-breaking: alphabetical by parameter name.
    """
    rankings = []
    for sweep in sweeps:
        f_nominal = sweep.predicted_frequencies_hz[len(sweep.predicted_frequencies_hz) // 2]
        f_max = max(sweep.predicted_frequencies_hz)
        f_min = min(sweep.predicted_frequencies_hz)
        metric = (f_max - f_min) / f_nominal if f_nominal > 0 else 0.0
        rankings.append((sweep.parameter, metric))

    # Sort descending by metric, then alphabetically for tie-breaking
    rankings.sort(key=lambda x: (-x[1], x[0]))
    return tuple(rankings)


def interpret_sweep(sweep: SensitivitySweep) -> str:
    """Generate human-readable interpretation of a sweep.

    Args:
        sweep: A SensitivitySweep object.

    Returns:
        One-sentence interpretation string.
    """
    f_nominal = sweep.predicted_frequencies_hz[len(sweep.predicted_frequencies_hz) // 2]
    f_max = max(sweep.predicted_frequencies_hz)
    f_min = min(sweep.predicted_frequencies_hz)
    metric = (f_max - f_min) / f_nominal if f_nominal > 0 else 0.0

    if sweep.parameter == "speed":
        return (
            f"{metric * 100:.0f}% speed change shifts f by ±{metric * 100:.0f}% "
            "(first-order linear relationship)."
        )
    elif sweep.parameter == "width":
        return (
            f"{metric * 100:.0f}% width change shifts f by ±{metric * 100:.0f}% "
            "(inverse relationship; frequency decreases with increasing width)."
        )
    elif sweep.parameter == "spacing":
        return (
            f"{metric * 100:.0f}% spacing change shifts f by ±{metric * 100:.0f}% "
            "(inverse relationship; sensitivity concentrated at short spacing)."
        )
    elif sweep.parameter == "depth":
        return (
            "Depth is unmodeled in the first-order frequency equation; "
            "this sweep documents a blind spot. "
            "Depth sensitivity may matter in the empirical calibration."
        )
    else:
        return f"Parameter '{sweep.parameter}' sensitivity: {metric * 100:.1f}%."


def compute_analytical_sensitivity(
    speed_m_s: float,
    spacing_m: float,
    width_m: float,
    calibration_factor: float = 1.0,
) -> AnalyticalSensitivity:
    """Compute analytical partial derivatives of f = k*v/(s+w).

    Args:
        speed_m_s: Vehicle speed in m/s.
        spacing_m: Clear spacing in m.
        width_m: Groove width in m.
        calibration_factor: Dimensionless calibration factor k.

    Returns:
        AnalyticalSensitivity with all partial derivatives and percent sensitivities.
    """
    denom = spacing_m + width_m
    calibration_factor * speed_m_s / denom

    df_dv = calibration_factor / denom
    df_ds = -calibration_factor * speed_m_s / (denom * denom)
    df_dw = -calibration_factor * speed_m_s / (denom * denom)
    df_dk = speed_m_s / denom

    # Percent sensitivities: (df/dp) * p / f
    # For speed: (k/(s+w)) * v / (k*v/(s+w)) = 1.0
    # For spacing: (-k*v/(s+w)^2) * s / (k*v/(s+w)) = -s/(s+w)
    # For width: (-k*v/(s+w)^2) * w / (k*v/(s+w)) = -w/(s+w)
    # For calibration: (v/(s+w)) * k / (k*v/(s+w)) = 1.0
    percent_df_dv = 1.0
    percent_df_ds = -spacing_m / denom
    percent_df_dw = -width_m / denom
    percent_df_dk = 1.0

    return AnalyticalSensitivity(
        df_dv=df_dv,
        df_ds=df_ds,
        df_dw=df_dw,
        df_dk=df_dk,
        percent_df_dv=percent_df_dv,
        percent_df_ds=percent_df_ds,
        percent_df_dw=percent_df_dw,
        percent_df_dk=percent_df_dk,
    )
