from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from typing import Any

from audio_musical_road.constraints.checker import check_layout
from audio_musical_road.constraints.log import TransformationEntry, TransformationLog
from audio_musical_road.constraints.rules import DesignParameters
from audio_musical_road.constraints.transforms import (
    drop_event,
    shift_event_octaves,
)
from audio_musical_road.errors import UnresolvableError
from audio_musical_road.geometry.layout import Layout, compile_layout
from audio_musical_road.melody.schemas import Melody


class OptimizeStatus(StrEnum):
    """Status of the optimization process."""

    OK = "ok"
    OPTIMIZED = "optimized"
    INFEASIBLE = "infeasible"
    NEEDS_SPEED_CHANGE = "needs_speed_change"


@dataclass(frozen=True)
class OptimizeResult:
    """Result of the optimization process.

    Attributes:
        status: Optimization status.
        layout: The final layout (None if optimization failed completely).
        melody: The post-transformation melody (None if no layout).
        log: Complete transformation log.
        recommendation: Human-readable recommendation (for NEEDS_SPEED_CHANGE).
    """

    status: OptimizeStatus
    layout: Layout | None
    melody: Melody | None
    log: TransformationLog
    recommendation: str | None


def _count_hard_failures(melody: Melody, params: DesignParameters) -> int:
    """Compile layout and count hard constraint failures."""
    try:
        layout = compile_layout(
            melody=melody,
            speed_m_s=params.target_speed_m_s,
            groove_width_m=params.groove_width_m,
            depth_m=params.groove_depth_m,
            calibration_factor=1.0,  # Default calibration
        )
    except Exception:
        # If compilation fails, count as many failures as possible
        return 999

    report = check_layout(layout, params, melody)
    return len(report.hard_failures)


def _calculate_speed_recommendation(
    melody: Melody,
    params: DesignParameters,
) -> str | None:
    """Calculate speed recommendation for budget failures.

    Solves: total_length = sum(v * d_i) + transitions <= budget
    For a given melody, total_length is proportional to speed.
    """
    if params.road_length_budget_m is None:
        return None

    try:
        # Compile at current speed to get base length
        layout = compile_layout(
            melody=melody,
            speed_m_s=params.target_speed_m_s,
            groove_width_m=params.groove_width_m,
            depth_m=params.groove_depth_m,
            calibration_factor=1.0,
        )

        current_length = layout.total_length_m
        budget = params.road_length_budget_m

        if current_length <= budget:
            return None

        # Length scales linearly with speed
        # required_speed = current_speed * (budget / current_length)
        # But we need to stay within speed limits
        required_speed_m_s = params.target_speed_m_s * (budget / current_length)

        # Check if within allowed speed range
        if params.speed_min_m_s <= required_speed_m_s <= params.speed_max_m_s:
            required_kmh = required_speed_m_s * 3.6
            if required_speed_m_s < params.target_speed_m_s:
                return f"decrease speed to {required_kmh:.1f} km/h to fit budget"
            else:
                return f"increase speed to {required_kmh:.1f} km/h to fit budget"
        elif required_speed_m_s > params.speed_max_m_s:
            max_kmh = params.speed_max_m_s * 3.6
            return (
                f"budget requires {required_speed_m_s * 3.6:.1f} km/h, "
                f"but maximum is {max_kmh:.1f} km/h"
            )
        else:
            min_kmh = params.speed_min_m_s * 3.6
            return (
                f"budget requires {required_speed_m_s * 3.6:.1f} km/h, "
                f"but minimum is {min_kmh:.1f} km/h"
            )

    except Exception:
        return None


def optimize(
    melody: Melody,
    params: DesignParameters,
    max_iterations: int = 100,
) -> OptimizeResult:
    """Optimize a melody to satisfy constraints.

    Priority-ordered pipeline:
    1. Check if already feasible.
    2. Octave shift (downward first) for infeasible frequencies.
    3. Duration compression for budget/repetition failures.
    4. Note drop as last resort.
    5. Speed recommendation if budget is the only issue.

    Args:
        melody: The input melody to optimize.
        params: Design parameters including constraints.
        max_iterations: Maximum iterations for iterative transforms.

    Returns:
        OptimizeResult with status, layout, transformed melody, log, and recommendation.
    """
    if not melody.events:
        raise UnresolvableError("melody has no events")

    log_entries: list[TransformationEntry] = []
    rejection_entries: list[TransformationEntry] = []

    # Step 1: Check if already feasible
    initial_failures = _count_hard_failures(melody, params)

    if initial_failures == 0:
        # Already feasible
        layout = compile_layout(
            melody=melody,
            speed_m_s=params.target_speed_m_s,
            groove_width_m=params.groove_width_m,
            depth_m=params.groove_depth_m,
            calibration_factor=1.0,
        )
        return OptimizeResult(
            status=OptimizeStatus.OK,
            layout=layout,
            melody=melody,
            log=TransformationLog(
                entries=tuple(),
                rejections=tuple(),
                initial_hard_failures=0,
                final_hard_failures=0,
            ),
            recommendation=None,
        )

    current_melody: Melody = melody
    current_failures = initial_failures

    # Step 2: Octave shift
    # Try shifts for each event that might have frequency issues
    for event in current_melody.events:
        if event.midi_note is None:
            continue

        # Try all shifts and pick the best one
        best_shift: int | None = None
        best_new_melody: Melody | None = None
        best_new_failures = current_failures

        for shift in [-12, 12, -24, 24]:
            new_midi = event.midi_note + shift
            if not (0 <= new_midi <= 127):
                continue

            try:
                new_melody = shift_event_octaves(current_melody, event.id, shift)
                new_failures = _count_hard_failures(new_melody, params)

                if new_failures < best_new_failures:
                    best_shift = shift
                    best_new_melody = new_melody
                    best_new_failures = new_failures
                else:
                    # Log rejected attempt
                    rejection_entries.append(
                        TransformationEntry(
                            transform_type="octave_shift",
                            event_id=event.id,
                            parameter="midi_note",
                            original_value=event.midi_note,
                            new_value=new_midi,
                            reason=(
                                f"Shift by {shift} semitones rejected: "
                                f"does not reduce hard failures "
                                f"({new_failures} >= {best_new_failures})"
                            ),
                            rule_triggered="repetition_distance_min",
                        )
                    )
            except Exception:
                continue

        if best_shift is not None:
            assert best_new_melody is not None
            log_entries.append(
                TransformationEntry(
                    transform_type="octave_shift",
                    event_id=event.id,
                    parameter="midi_note",
                    original_value=event.midi_note,
                    new_value=event.midi_note + best_shift,
                    reason=f"Shift by {best_shift} semitones to resolve constraint violations",
                    rule_triggered="repetition_distance_min",
                )
            )
            current_melody = best_new_melody
            current_failures = best_new_failures

    # Re-check after octave shifts
    if current_failures == 0:
        layout = compile_layout(
            melody=current_melody,
            speed_m_s=params.target_speed_m_s,
            groove_width_m=params.groove_width_m,
            depth_m=params.groove_depth_m,
            calibration_factor=1.0,
        )
        return OptimizeResult(
            status=OptimizeStatus.OPTIMIZED,
            layout=layout,
            melody=current_melody,
            log=TransformationLog(
                entries=tuple(log_entries),
                rejections=tuple(rejection_entries),
                initial_hard_failures=initial_failures,
                final_hard_failures=0,
            ),
            recommendation=None,
        )

    # Step 3: Duration compression (if budget is an issue or repetition distance)
    # Only apply if budget is set or we still have failures
    if params.road_length_budget_m is not None or current_failures > 0:
        # Try scaling durations
        scale_factor = 0.9
        for _iteration in range(min(max_iterations, 20)):  # Cap duration iterations
            new_events: list[Any] = []
            for event in current_melody.events:
                new_duration = max(event.duration_s * scale_factor, params.min_note_duration_s)
                new_event = event.model_copy(
                    update={"duration_s": new_duration, "edited_by_user": True}
                )
                new_events.append(new_event)

            # Rebuild melody with adjusted start times
            adjusted_events: list[Any] = []
            current_time = 0.0
            for event in new_events:
                adjusted_event = event.model_copy(update={"start_time_s": current_time})
                adjusted_events.append(adjusted_event)
                current_time += event.duration_s

            new_melody = Melody(
                melody_id=current_melody.melody_id,
                source=current_melody.source,
                events=adjusted_events,  # type: ignore[arg-type]
                preprocessing_log=current_melody.preprocessing_log,
            )

            new_failures = _count_hard_failures(new_melody, params)

            # For budget failures, also check if length is decreasing even if failure count same
            length_improved = False
            if params.road_length_budget_m is not None:
                try:
                    old_layout = compile_layout(
                        melody=current_melody,
                        speed_m_s=params.target_speed_m_s,
                        groove_width_m=params.groove_width_m,
                        depth_m=params.groove_depth_m,
                        calibration_factor=1.0,
                    )
                    new_layout = compile_layout(
                        melody=new_melody,
                        speed_m_s=params.target_speed_m_s,
                        groove_width_m=params.groove_width_m,
                        depth_m=params.groove_depth_m,
                        calibration_factor=1.0,
                    )
                    length_improved = new_layout.total_length_m < old_layout.total_length_m
                except Exception:
                    pass

            if new_failures < current_failures or length_improved:
                # Log each scaled event
                for orig, new in zip(current_melody.events, new_melody.events, strict=False):
                    if orig.duration_s != new.duration_s:
                        log_entries.append(
                            TransformationEntry(
                                transform_type="duration_scale",
                                event_id=orig.id,
                                parameter="duration_s",
                                original_value=orig.duration_s,
                                new_value=new.duration_s,
                                reason=(
                                    f"Scale duration by {scale_factor} to fit budget/constraints"
                                ),
                                rule_triggered="road_length_budget",
                            )
                        )
                current_melody = new_melody
                current_failures = new_failures
                # Continue iterating
            else:
                # Log rejected attempt
                for orig, new in zip(current_melody.events, new_melody.events, strict=False):
                    if orig.duration_s != new.duration_s:
                        rejection_entries.append(
                            TransformationEntry(
                                transform_type="duration_scale",
                                event_id=orig.id,
                                parameter="duration_s",
                                original_value=orig.duration_s,
                                new_value=new.duration_s,
                                reason=(
                                    f"Scale by {scale_factor} rejected: "
                                    f"no improvement in failures or length"
                                ),
                                rule_triggered="road_length_budget",
                            )
                        )
                break  # No improvement from further scaling

    # Re-check after duration compression
    if current_failures == 0:
        layout = compile_layout(
            melody=current_melody,
            speed_m_s=params.target_speed_m_s,
            groove_width_m=params.groove_width_m,
            depth_m=params.groove_depth_m,
            calibration_factor=1.0,
        )
        return OptimizeResult(
            status=OptimizeStatus.OPTIMIZED,
            layout=layout,
            melody=current_melody,
            log=TransformationLog(
                entries=tuple(log_entries),
                rejections=tuple(rejection_entries),
                initial_hard_failures=initial_failures,
                final_hard_failures=0,
            ),
            recommendation=None,
        )

    # Step 4: Note drop
    while current_failures > 0 and len(current_melody.events) > 1:
        try:
            last_event_id = current_melody.events[-1].id
            new_melody = drop_event(current_melody, last_event_id)
            new_failures = _count_hard_failures(new_melody, params)

            # Check if dropping helped: either fewer hard failures, or length improved (for budget)
            length_improved = False
            if params.road_length_budget_m is not None:
                try:
                    old_layout = compile_layout(
                        melody=current_melody,
                        speed_m_s=params.target_speed_m_s,
                        groove_width_m=params.groove_width_m,
                        depth_m=params.groove_depth_m,
                        calibration_factor=1.0,
                    )
                    new_layout = compile_layout(
                        melody=new_melody,
                        speed_m_s=params.target_speed_m_s,
                        groove_width_m=params.groove_width_m,
                        depth_m=params.groove_depth_m,
                        calibration_factor=1.0,
                    )
                    length_improved = new_layout.total_length_m < old_layout.total_length_m
                except Exception:
                    pass

            if new_failures < current_failures or length_improved:
                log_entries.append(
                    TransformationEntry(
                        transform_type="note_drop",
                        event_id=last_event_id,
                        parameter="removed",
                        original_value=None,
                        new_value=None,
                        reason="Drop last event to fit budget/resolve constraints",
                        rule_triggered="road_length_budget",
                    )
                )
                current_melody = new_melody
                current_failures = new_failures
            else:
                # Log rejected drop attempt
                rejection_entries.append(
                    TransformationEntry(
                        transform_type="note_drop",
                        event_id=last_event_id,
                        parameter="removed",
                        original_value=None,
                        new_value=None,
                        reason="Drop rejected: does not reduce hard failures or improve length",
                        rule_triggered="road_length_budget",
                    )
                )
                # Dropping didn't help, stop dropping
                break
        except Exception:
            break

    # Final check
    if current_failures == 0:
        layout = compile_layout(
            melody=current_melody,
            speed_m_s=params.target_speed_m_s,
            groove_width_m=params.groove_width_m,
            depth_m=params.groove_depth_m,
            calibration_factor=1.0,
        )
        return OptimizeResult(
            status=OptimizeStatus.OPTIMIZED,
            layout=layout,
            melody=current_melody,
            log=TransformationLog(
                entries=tuple(log_entries),
                rejections=tuple(rejection_entries),
                initial_hard_failures=initial_failures,
                final_hard_failures=0,
            ),
            recommendation=None,
        )

    # Step 5: Speed recommendation (only for budget failures)
    recommendation = _calculate_speed_recommendation(melody, params)
    if recommendation and params.road_length_budget_m is not None:
        # Check if the only remaining failure is budget
        try:
            layout = compile_layout(
                melody=current_melody,
                speed_m_s=params.target_speed_m_s,
                groove_width_m=params.groove_width_m,
                depth_m=params.groove_depth_m,
                calibration_factor=1.0,
            )
            report = check_layout(layout, params, current_melody)
            # If only road_length_budget is failing
            hard_rules = {r.rule_name for r in report.hard_failures}
            if hard_rules == {"road_length_budget"} or hard_rules == set():
                return OptimizeResult(
                    status=OptimizeStatus.NEEDS_SPEED_CHANGE,
                    layout=layout,
                    melody=current_melody,
                    log=TransformationLog(
                        entries=tuple(log_entries),
                        rejections=tuple(rejection_entries),
                        initial_hard_failures=initial_failures,
                        final_hard_failures=len(report.hard_failures),
                    ),
                    recommendation=recommendation,
                )
        except Exception:
            pass

    # Step 6: Infeasible - return best effort
    try:
        layout = compile_layout(
            melody=current_melody,
            speed_m_s=params.target_speed_m_s,
            groove_width_m=params.groove_width_m,
            depth_m=params.groove_depth_m,
            calibration_factor=1.0,
        )
    except Exception:
        layout = None

    return OptimizeResult(
        status=OptimizeStatus.INFEASIBLE,
        layout=layout,
        melody=current_melody,
        log=TransformationLog(
            entries=tuple(log_entries),
            rejections=tuple(rejection_entries),
            initial_hard_failures=initial_failures,
            final_hard_failures=current_failures,
        ),
        recommendation=recommendation,
    )
