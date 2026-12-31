from __future__ import annotations

import math
from dataclasses import dataclass

from audio_musical_road.errors import (
    UnitMismatchError,
)
from audio_musical_road.geometry.grooves import Groove, generate_grooves
from audio_musical_road.melody.schemas import Melody, MusicalEvent

MIN_REST_GAP_S = 0.02


@dataclass(frozen=True)
class Segment:
    """A road segment corresponding to one musical event.

    Attributes:
        segment_id: Unique segment identifier (e.g., "seg_0001").
        event: The musical event this segment represents.
        start_chainage_m: Start chainage in metres.
        end_chainage_m: End chainage in metres (start + n_complete * rep_m).
        spacing_m: Clear spacing between grooves in metres.
        repetition_distance_m: Repetition distance (spacing + width) in metres.
        grooves: Tuple of grooves in this segment.
    """

    segment_id: str
    event: MusicalEvent
    start_chainage_m: float
    end_chainage_m: float
    spacing_m: float
    repetition_distance_m: float
    grooves: tuple[Groove, ...]


@dataclass(frozen=True)
class Transition:
    """A transition zone between two segments (no grooves).

    Attributes:
        from_segment_id: ID of the preceding segment, or None for start.
        to_segment_id: ID of the following segment, or None for end.
        start_chainage_m: Start chainage of transition in metres.
        end_chainage_m: End chainage of transition in metres.
        length_m: Transition length in metres (>= max of adjacent repetition distances).
    """

    from_segment_id: str | None
    to_segment_id: str | None
    start_chainage_m: float
    end_chainage_m: float
    length_m: float


@dataclass(frozen=True)
class Layout:
    """Complete road groove layout for a melody.

    Attributes:
        speed_m_s: Vehicle speed in m/s.
        groove_width_m: Groove width in m.
        depth_m: Groove depth in m.
        calibration_factor: Dimensionless calibration factor k.
        segments: Tuple of road segments in chainage order.
        transitions: Tuple of transition zones between segments.
        total_length_m: Total layout length in metres.
    """

    speed_m_s: float
    groove_width_m: float
    depth_m: float
    calibration_factor: float
    segments: tuple[Segment, ...]
    transitions: tuple[Transition, ...]
    total_length_m: float


def compile_layout(
    melody: Melody,
    speed_m_s: float,
    groove_width_m: float,
    depth_m: float,
    calibration_factor: float = 1.0,
    preserve_rests: bool = False,
) -> Layout:
    """Compile a melody into a road groove layout.

    Args:
        melody: The melody to compile.
        speed_m_s: Vehicle speed in m/s (must be positive and finite).
        groove_width_m: Groove width in m (must be positive and finite).
        depth_m: Groove depth in m (must be positive and finite).
        calibration_factor: Dimensionless calibration factor k (default 1.0).
        preserve_rests: Preserve inter-event gaps of at least 20 ms as additional
            ungrooved transition length.

    Returns:
        Layout containing segments, transitions, and total length.

    Raises:
        UnitMismatchError: If any input parameter is non-finite or non-positive.
        InfeasibleFrequencyError: If any event's frequency requires non-positive spacing.
        NoteTooShortError: If any event produces zero complete grooves.
    """
    # Validate inputs
    if not math.isfinite(speed_m_s) or speed_m_s <= 0:
        raise UnitMismatchError("speed_m_s", "positive finite", str(speed_m_s))
    if not math.isfinite(groove_width_m) or groove_width_m <= 0:
        raise UnitMismatchError("groove_width_m", "positive finite", str(groove_width_m))
    if not math.isfinite(depth_m) or depth_m <= 0:
        raise UnitMismatchError("depth_m", "positive finite", str(depth_m))
    if not math.isfinite(calibration_factor) or calibration_factor <= 0:
        raise UnitMismatchError("calibration_factor", "positive finite", str(calibration_factor))

    segments: list[Segment] = []
    transitions: list[Transition] = []
    cursor = 0.0

    for i, event in enumerate(melody.events):
        # Generate grooves for this event
        grooves = generate_grooves(
            event=event,
            speed_m_s=speed_m_s,
            groove_width_m=groove_width_m,
            depth_m=depth_m,
            start_chainage_m=cursor,
            calibration_factor=calibration_factor,
        )

        # Compute spacing and repetition distance
        from audio_musical_road.physics.frequency import (
            frequency_to_spacing,
            repetition_distance_m,
        )

        spacing_m = frequency_to_spacing(
            event.pitch_hz, speed_m_s, groove_width_m, calibration_factor
        )
        rep_m = repetition_distance_m(spacing_m, groove_width_m)

        # Segment spans from cursor to cursor + n_complete * rep_m
        segment_start = cursor
        segment_end = cursor + len(grooves) * rep_m

        segment = Segment(
            segment_id=f"seg_{i + 1:04d}",
            event=event,
            start_chainage_m=segment_start,
            end_chainage_m=segment_end,
            spacing_m=spacing_m,
            repetition_distance_m=rep_m,
            grooves=tuple(grooves),
        )
        segments.append(segment)

        # Advance cursor to end of segment
        cursor = segment_end

        # Add transition to next segment (if not last)
        if i < len(melody.events) - 1:
            # Next event's repetition distance
            next_event = melody.events[i + 1]
            next_spacing = frequency_to_spacing(
                next_event.pitch_hz, speed_m_s, groove_width_m, calibration_factor
            )
            next_rep = repetition_distance_m(next_spacing, groove_width_m)

            # Transition length >= max of current and next repetition distance
            transition_length = max(rep_m, next_rep)
            if preserve_rests:
                gap_s = next_event.start_time_s - (event.start_time_s + event.duration_s)
                if gap_s >= MIN_REST_GAP_S:
                    transition_length = max(transition_length, speed_m_s * gap_s)
            transition_start = cursor
            transition_end = cursor + transition_length

            transition = Transition(
                from_segment_id=segment.segment_id,
                to_segment_id=f"seg_{i + 2:04d}",
                start_chainage_m=transition_start,
                end_chainage_m=transition_end,
                length_m=transition_length,
            )
            transitions.append(transition)

            # Advance cursor past transition
            cursor = transition_end

    total_length = cursor

    return Layout(
        speed_m_s=speed_m_s,
        groove_width_m=groove_width_m,
        depth_m=depth_m,
        calibration_factor=calibration_factor,
        segments=tuple(segments),
        transitions=tuple(transitions),
        total_length_m=total_length,
    )
