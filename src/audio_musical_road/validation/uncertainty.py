from __future__ import annotations

import math
from dataclasses import dataclass

from audio_musical_road.errors import MusicalRoadError
from audio_musical_road.geometry.layout import Layout
from audio_musical_road.physics.frequency import spacing_to_frequency


@dataclass(frozen=True)
class UncertaintyResult:
    """Result of first-order uncertainty propagation."""

    nominal_frequency_hz: float
    sigma_frequency_hz: float
    relative_sigma: float
    lower_hz: float
    upper_hz: float
    contributions: dict[str, float]
    assumptions: tuple[str, ...]


def propagate_uncertainty(
    speed_m_s: float,
    sigma_speed_m_s: float,
    spacing_m: float,
    sigma_spacing_m: float,
    width_m: float,
    sigma_width_m: float,
    calibration_factor: float = 1.0,
    sigma_calibration: float = 0.0,
) -> UncertaintyResult:
    """First-order uncertainty propagation for f = k * v / (s + w).

    The relative variance is:
        (sigma_f / f)^2 =
            (sigma_v / v)^2
          + (sigma_k / k)^2
          + (sigma_s + sigma_w)^2 / (s + w)^2

    assuming independence of inputs. Correlation and non-linearity
    are NOT captured.

    Args:
        speed_m_s: Vehicle speed in m/s.
        sigma_speed_m_s: Standard uncertainty of speed in m/s.
        spacing_m: Clear spacing in m.
        sigma_spacing_m: Standard uncertainty of spacing in m.
        width_m: Groove width in m.
        sigma_width_m: Standard uncertainty of width in m.
        calibration_factor: Dimensionless calibration factor k (default 1.0).
        sigma_calibration: Standard uncertainty of calibration factor (default 0.0).

    Returns:
        UncertaintyResult with nominal frequency, sigma, bounds, and contributions.

    Raises:
        MusicalRoadError: If all input sigmas are zero (0/0 contribution).
    """
    # Validate inputs
    if speed_m_s <= 0 or not speed_m_s == speed_m_s:  # NaN check
        raise MusicalRoadError(
            "speed_m_s must be positive and finite", "propagate_uncertainty", "provide valid speed"
        )
    if spacing_m <= 0 or not spacing_m == spacing_m:
        raise MusicalRoadError(
            "spacing_m must be positive and finite",
            "propagate_uncertainty",
            "provide valid spacing",
        )
    if width_m <= 0 or not width_m == width_m:
        raise MusicalRoadError(
            "width_m must be positive and finite", "propagate_uncertainty", "provide valid width"
        )
    if calibration_factor <= 0 or not calibration_factor == calibration_factor:
        raise MusicalRoadError(
            "calibration_factor must be positive and finite",
            "propagate_uncertainty",
            "provide valid calibration",
        )

    # Compute nominal frequency
    f_nominal = spacing_to_frequency(
        spacing_m=spacing_m,
        groove_width_m=width_m,
        speed_m_s=speed_m_s,
        calibration_factor=calibration_factor,
    )

    # Compute relative variance components
    # (sigma_f / f)^2 = (sigma_v/v)^2 + (sigma_k/k)^2 + (sigma_s + sigma_w)^2 / (s + w)^2
    # Note: spacing and width are additive in denominator, so their sigmas add linearly

    rel_var_speed = (sigma_speed_m_s / speed_m_s) ** 2 if speed_m_s > 0 else 0.0
    rel_var_calibration = (
        (sigma_calibration / calibration_factor) ** 2 if calibration_factor > 0 else 0.0
    )
    denom = spacing_m + width_m
    rel_var_spacing_width = ((sigma_spacing_m + sigma_width_m) / denom) ** 2 if denom > 0 else 0.0

    total_rel_var = rel_var_speed + rel_var_calibration + rel_var_spacing_width

    if total_rel_var <= 0.0:
        raise MusicalRoadError(
            "All input sigmas are zero; cannot compute uncertainty",
            "propagate_uncertainty",
            "provide at least one non-zero sigma",
        )

    # Compute contributions as fractions of total relative variance
    contributions: dict[str, float] = {}
    if total_rel_var > 0:
        contributions["speed"] = rel_var_speed / total_rel_var
        contributions["calibration"] = rel_var_calibration / total_rel_var
        # Split spacing+width contribution proportionally to their individual sigmas
        sigma_sum = sigma_spacing_m + sigma_width_m
        if sigma_sum > 0:
            contributions["spacing"] = (sigma_spacing_m / sigma_sum) * (
                rel_var_spacing_width / total_rel_var
            )
            contributions["width"] = (sigma_width_m / sigma_sum) * (
                rel_var_spacing_width / total_rel_var
            )
        else:
            contributions["spacing"] = 0.0
            contributions["width"] = 0.0
    else:
        contributions["speed"] = 0.0
        contributions["calibration"] = 0.0
        contributions["spacing"] = 0.0
        contributions["width"] = 0.0

    # Ensure contributions sum to 1.0 within tolerance
    contrib_sum = sum(contributions.values())
    if not math.isclose(contrib_sum, 1.0, rel_tol=1e-9):
        # Normalize if needed
        for k in contributions:
            contributions[k] /= contrib_sum

    # Compute absolute sigma and bounds
    sigma_f = f_nominal * math.sqrt(total_rel_var)
    rel_sigma = math.sqrt(total_rel_var)
    lower = f_nominal - sigma_f
    upper = f_nominal + sigma_f

    # Build assumptions
    assumptions: list[str] = [
        "first-order approximation; assumes independence of inputs",
        (
            "model assumes f = k*v/(s+w); ignores tire-road resonance "
            "and speed-dependent tread effects"
        ),
    ]

    if sigma_calibration == 0.0:
        assumptions.append("calibration factor treated as exact (sigma_k = 0)")

    return UncertaintyResult(
        nominal_frequency_hz=f_nominal,
        sigma_frequency_hz=sigma_f,
        relative_sigma=rel_sigma,
        lower_hz=lower,
        upper_hz=upper,
        contributions=contributions,
        assumptions=tuple(assumptions),
    )


def propagate_over_layout(
    layout: Layout,
    sigma_speed_m_s: float,
    sigma_width_m: float,
    sigma_depth_m: float,
    sigma_spacing_m: float,
) -> tuple[UncertaintyResult, ...]:
    """Propagate uncertainty over all notes in a layout.

    Args:
        layout: Layout with segments containing notes and grooves.
        sigma_speed_m_s: Standard uncertainty of speed in m/s.
        sigma_width_m: Standard uncertainty of width in m.
        sigma_depth_m: Standard uncertainty of depth in m (unused; documented).
        sigma_spacing_m: Standard uncertainty of spacing in m (assumed identical across notes).

    Returns:
        Tuple of UncertaintyResult, one per segment/note.
    """
    results: list[UncertaintyResult] = []
    for segment in layout.segments:
        # Use the segment's spacing (already computed)
        spacing_m = segment.spacing_m

        # Use the segment's width derived from repetition distance - spacing
        width_m = segment.repetition_distance_m - spacing_m

        # Compute speed from the event's frequency: f = k*v/(s+w) => v = f*(s+w)/k
        # Use the layout's calibration factor
        f_event = segment.event.pitch_hz
        speed_m_s = f_event * (spacing_m + width_m) / layout.calibration_factor

        result = propagate_uncertainty(
            speed_m_s=speed_m_s,
            sigma_speed_m_s=sigma_speed_m_s,
            spacing_m=spacing_m,
            sigma_spacing_m=sigma_spacing_m,
            width_m=width_m,
            sigma_width_m=sigma_width_m,
            calibration_factor=layout.calibration_factor,
            sigma_calibration=0.0,
        )

        # Add depth assumption to each result
        depth_assumption = (
            "depth uncertainty (sigma_depth) is recorded but unmodeled "
            "in first-order frequency equation"
        )
        assumptions_with_depth = (*result.assumptions, depth_assumption)
        result = UncertaintyResult(
            nominal_frequency_hz=result.nominal_frequency_hz,
            sigma_frequency_hz=result.sigma_frequency_hz,
            relative_sigma=result.relative_sigma,
            lower_hz=result.lower_hz,
            upper_hz=result.upper_hz,
            contributions=result.contributions,
            assumptions=assumptions_with_depth,
        )

        results.append(result)

    return tuple(results)
