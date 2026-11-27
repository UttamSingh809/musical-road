from __future__ import annotations

from dataclasses import dataclass

from audio_musical_road.errors import NoteTooShortError
from audio_musical_road.melody.schemas import MusicalEvent
from audio_musical_road.physics.duration import duration_to_length
from audio_musical_road.physics.frequency import (
    frequency_to_spacing,
    repetition_distance_m,
)


@dataclass(frozen=True)
class Groove:
    """A single groove in the road layout.

    Attributes:
        chainage_m: Chainage position in metres from start.
        groove_width_m: Groove width in metres.
        depth_m: Groove depth in metres.
        note_id: ID of the musical event this groove belongs to.
        predicted_frequency_hz: Predicted excitation frequency in Hz.
    """

    chainage_m: float
    groove_width_m: float
    depth_m: float
    note_id: str
    predicted_frequency_hz: float


def generate_grooves(
    event: MusicalEvent,
    speed_m_s: float,
    groove_width_m: float,
    depth_m: float,
    start_chainage_m: float,
    calibration_factor: float,
) -> list[Groove]:
    """Generate grooves for a single musical event.

    Args:
        event: Musical event to generate grooves for.
        speed_m_s: Vehicle speed in m/s.
        groove_width_m: Groove width in m.
        depth_m: Groove depth in m.
        start_chainage_m: Starting chainage in m.
        calibration_factor: Dimensionless calibration factor k.

    Returns:
        List of Groove objects.

    Raises:
        InfeasibleFrequencyError: If the event's frequency requires non-positive spacing.
        NoteTooShortError: If the event produces zero complete grooves.
    """
    # Compute spacing and repetition distance
    spacing_m = frequency_to_spacing(event.pitch_hz, speed_m_s, groove_width_m, calibration_factor)
    rep_m = repetition_distance_m(spacing_m, groove_width_m)

    # Compute event length and number of complete grooves
    length_m = duration_to_length(event.duration_s, speed_m_s)
    n_complete = int(length_m // rep_m)  # math.floor for positive numbers

    if n_complete < 1:
        raise NoteTooShortError(
            note_id=event.id,
            duration_s=event.duration_s,
            length_m=length_m,
            repetition_distance_m=rep_m,
        )

    # Generate grooves
    grooves: list[Groove] = []
    for i in range(n_complete):
        chainage = start_chainage_m + i * rep_m
        groove = Groove(
            chainage_m=chainage,
            groove_width_m=groove_width_m,
            depth_m=depth_m,
            note_id=event.id,
            predicted_frequency_hz=event.pitch_hz * calibration_factor,
        )
        grooves.append(groove)

    return grooves
