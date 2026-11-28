from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from audio_musical_road.constraints.results import ConstraintResult, RuleOutcome, Severity
from audio_musical_road.geometry.layout import Layout
from audio_musical_road.melody.schemas import Melody


@dataclass(frozen=True)
class DesignParameters:
    """Design parameters for constraint checking.

    These are the per-compile inputs the rules need beyond the Layout itself.

    Attributes:
        target_speed_m_s: Vehicle speed in m/s.
        groove_width_m: Groove width in m.
        groove_depth_m: Groove depth in m.
        road_length_budget_m: Optional road length budget in m.
        min_repetition_distance_m: Minimum repetition distance (30 mm hard floor).
        speed_min_m_s: Minimum speed (40 km/h).
        speed_max_m_s: Maximum speed (60 km/h).
        depth_min_m: Minimum groove depth (3 mm).
        depth_max_m: Maximum groove depth (5 mm).
        width_min_m: Minimum groove width (20 mm).
        min_note_duration_s: Minimum note duration (100 ms).
        tight_tolerance_margin_m: Margin for tight tolerance warning (2 mm).
        large_interval_semitones: Large interval threshold in semitones (12).
    """

    target_speed_m_s: float
    groove_width_m: float
    groove_depth_m: float
    road_length_budget_m: float | None
    min_repetition_distance_m: float = 0.030  # 30 mm hard floor (project decision)
    speed_min_m_s: float = 40_000.0 / 3600.0  # 40 km/h (2024 FEM study optimal range)
    speed_max_m_s: float = 60_000.0 / 3600.0  # 60 km/h (2024 FEM study optimal range)
    depth_min_m: float = 0.003  # 3 mm (2024 FEM study depth optimum)
    depth_max_m: float = 0.005  # 5 mm (2024 FEM study depth optimum)
    width_min_m: float = 0.020  # 20 mm (2024 FEM study width optimum)
    min_note_duration_s: float = 0.100  # 100 ms (audibility)
    tight_tolerance_margin_m: float = 0.002  # 2 mm (airport grooving spec +/-2 mm)
    large_interval_semitones: int = 12  # 12 semitones = 1 octave (perceptual)


def check_speed_in_range(
    layout: Layout,
    params: DesignParameters,
) -> RuleOutcome:
    """Check that vehicle speed is within the optimal range [40, 60] km/h.

    Source: 2024 FEM study of tire-groove vibro-acoustic behavior.
    """
    results: list[ConstraintResult] = []
    speed = layout.speed_m_s

    if speed < params.speed_min_m_s:
        results.append(
            ConstraintResult(
                rule_name="speed_in_range",
                severity=Severity.FAIL,
                message=(
                    f"Speed {speed:.3f} m/s ({speed * 3.6:.1f} km/h) "
                    f"below minimum {params.speed_min_m_s:.3f} m/s "
                    f"({params.speed_min_m_s * 3.6:.1f} km/h)"
                ),
                offending_value=speed,
                limit=params.speed_min_m_s,
                source=(
                    "2024 FEM study of tire-groove vibro-acoustic behavior: "
                    "optimal range 40-60 km/h"
                ),
            )
        )
    elif speed > params.speed_max_m_s:
        results.append(
            ConstraintResult(
                rule_name="speed_in_range",
                severity=Severity.FAIL,
                message=(
                    f"Speed {speed:.3f} m/s ({speed * 3.6:.1f} km/h) "
                    f"above maximum {params.speed_max_m_s:.3f} m/s "
                    f"({params.speed_max_m_s * 3.6:.1f} km/h)"
                ),
                offending_value=speed,
                limit=params.speed_max_m_s,
                source=(
                    "2024 FEM study of tire-groove vibro-acoustic behavior: "
                    "optimal range 40-60 km/h"
                ),
            )
        )

    return RuleOutcome(rule_name="speed_in_range", results=tuple(results))


def check_groove_depth_in_range(
    layout: Layout,
    params: DesignParameters,
) -> RuleOutcome:
    """Check that groove depth is within [3, 5] mm range.

    Source: 2024 FEM study of tire-groove vibro-acoustic behavior (3-5 mm depth optimum).
    """
    results: list[ConstraintResult] = []
    depth = layout.depth_m

    if depth < params.depth_min_m:
        results.append(
            ConstraintResult(
                rule_name="groove_depth_in_range",
                severity=Severity.FAIL,
                message=(
                    f"Groove depth {depth * 1000:.1f} mm "
                    f"below minimum {params.depth_min_m * 1000:.1f} mm"
                ),
                offending_value=depth,
                limit=params.depth_min_m,
                source=(
                    "2024 FEM study of tire-groove vibro-acoustic behavior: 3-5 mm depth optimum"
                ),
            )
        )
    elif depth > params.depth_max_m:
        results.append(
            ConstraintResult(
                rule_name="groove_depth_in_range",
                severity=Severity.FAIL,
                message=(
                    f"Groove depth {depth * 1000:.1f} mm "
                    f"above maximum {params.depth_max_m * 1000:.1f} mm"
                ),
                offending_value=depth,
                limit=params.depth_max_m,
                source=(
                    "2024 FEM study of tire-groove vibro-acoustic behavior: 3-5 mm depth optimum"
                ),
            )
        )

    return RuleOutcome(rule_name="groove_depth_in_range", results=tuple(results))


def check_groove_width_minimum(
    layout: Layout,
    params: DesignParameters,
) -> RuleOutcome:
    """Check that groove width meets minimum 20 mm.

    Source: 2024 FEM study of tire-groove vibro-acoustic behavior (>=20 mm width optimum).
    """
    results: list[ConstraintResult] = []
    width = layout.groove_width_m

    if width < params.width_min_m:
        results.append(
            ConstraintResult(
                rule_name="groove_width_minimum",
                severity=Severity.FAIL,
                message=(
                    f"Groove width {width * 1000:.1f} mm "
                    f"below minimum {params.width_min_m * 1000:.1f} mm"
                ),
                offending_value=width,
                limit=params.width_min_m,
                source=(
                    "2024 FEM study of tire-groove vibro-acoustic behavior: >=20 mm width optimum"
                ),
            )
        )

    return RuleOutcome(rule_name="groove_width_minimum", results=tuple(results))


def check_repetition_distance_min(
    layout: Layout,
    params: DesignParameters,
) -> RuleOutcome:
    """Check that every segment's repetition distance meets the 30 mm minimum.

    Source: Project decision: minimum repetition 30 mm (documented as such).
    """
    results: list[ConstraintResult] = []

    for segment in layout.segments:
        rep = segment.repetition_distance_m
        if rep < params.min_repetition_distance_m:
            results.append(
                ConstraintResult(
                    rule_name="repetition_distance_min",
                    severity=Severity.FAIL,
                    message=(
                        f"Segment {segment.segment_id} repetition distance "
                        f"{rep * 1000:.1f} mm below minimum "
                        f"{params.min_repetition_distance_m * 1000:.1f} mm"
                    ),
                    offending_value=rep,
                    limit=params.min_repetition_distance_m,
                    source="Project decision: minimum repetition 30 mm",
                )
            )

    return RuleOutcome(rule_name="repetition_distance_min", results=tuple(results))


def check_road_length_budget(
    layout: Layout,
    params: DesignParameters,
) -> RuleOutcome:
    """Check that total layout length does not exceed the budget.

    Source: Project parameter (road_length_budget_m).
    """
    results: list[ConstraintResult] = []

    if params.road_length_budget_m is not None:
        total = layout.total_length_m
        if total > params.road_length_budget_m:
            results.append(
                ConstraintResult(
                    rule_name="road_length_budget",
                    severity=Severity.FAIL,
                    message=(
                        f"Total road length {total:.3f} m "
                        f"exceeds budget {params.road_length_budget_m:.3f} m"
                    ),
                    offending_value=total,
                    limit=params.road_length_budget_m,
                    source="Project parameter: road_length_budget_m",
                )
            )

    return RuleOutcome(rule_name="road_length_budget", results=tuple(results))


def check_tight_tolerance(
    layout: Layout,
    params: DesignParameters,
) -> RuleOutcome:
    """Warn when repetition distance is within tolerance margin of minimum.

    Source: Airport grooving spec: +/-2 mm center-to-center tolerance.
    """
    results: list[ConstraintResult] = []
    threshold = params.min_repetition_distance_m + params.tight_tolerance_margin_m

    for segment in layout.segments:
        rep = segment.repetition_distance_m
        if rep < threshold:
            results.append(
                ConstraintResult(
                    rule_name="tight_tolerance",
                    severity=Severity.WARN,
                    message=(
                        f"Segment {segment.segment_id} repetition distance "
                        f"{rep * 1000:.1f} mm within "
                        f"{params.tight_tolerance_margin_m * 1000:.1f} mm of minimum"
                    ),
                    offending_value=rep,
                    limit=threshold,
                    source="Airport grooving spec: +/-2 mm center-to-center tolerance",
                )
            )

    return RuleOutcome(rule_name="tight_tolerance", results=tuple(results))


def check_note_duration_minimum(
    layout: Layout,
    params: DesignParameters,
    melody: Melody,
) -> RuleOutcome:
    """Warn when any event duration is below the minimum.

    Source: Audibility threshold (100 ms minimum note duration).
    """
    results: list[ConstraintResult] = []

    for event in melody.events:
        if event.duration_s < params.min_note_duration_s:
            results.append(
                ConstraintResult(
                    rule_name="note_duration_minimum",
                    severity=Severity.WARN,
                    message=(
                        f"Event {event.id} duration "
                        f"{event.duration_s * 1000:.1f} ms below minimum "
                        f"{params.min_note_duration_s * 1000:.1f} ms"
                    ),
                    offending_value=event.duration_s,
                    limit=params.min_note_duration_s,
                    source="Audibility threshold: minimum note duration 100 ms",
                )
            )

    return RuleOutcome(rule_name="note_duration_minimum", results=tuple(results))


def check_large_interval(
    layout: Layout,
    params: DesignParameters,
    melody: Melody,
) -> RuleOutcome:
    """Warn when adjacent notes have an interval larger than threshold.

    Source: Perceptual threshold (configurable, default 12 semitones = 1 octave).
    """
    results: list[ConstraintResult] = []

    for i in range(len(melody.events) - 1):
        event1 = melody.events[i]
        event2 = melody.events[i + 1]

        if event1.midi_note is not None and event2.midi_note is not None:
            interval = abs(event2.midi_note - event1.midi_note)
            if interval > params.large_interval_semitones:
                results.append(
                    ConstraintResult(
                        rule_name="large_interval",
                        severity=Severity.WARN,
                        message=(
                            f"Large interval between {event1.id} (MIDI {event1.midi_note}) "
                            f"and {event2.id} (MIDI {event2.midi_note}): "
                            f"{interval} semitones > {params.large_interval_semitones}"
                        ),
                        offending_value=float(interval),
                        limit=float(params.large_interval_semitones),
                        source="Perceptual threshold: large interval > 12 semitones",
                    )
                )

    return RuleOutcome(rule_name="large_interval", results=tuple(results))


# Module-level tuple of all rules in deterministic order (hard rules first, then soft)
RULES: tuple[Callable[..., RuleOutcome], ...] = (
    check_speed_in_range,
    check_groove_depth_in_range,
    check_groove_width_minimum,
    check_repetition_distance_min,
    check_road_length_budget,
    check_tight_tolerance,
    check_note_duration_minimum,
    check_large_interval,
)
