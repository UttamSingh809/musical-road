"""Read-only melody feasibility analysis for the workbench API."""

from __future__ import annotations

from audio_musical_road.constraints.rules import DesignParameters
from audio_musical_road.melody.schemas import Melody
from audio_musical_road.safety import get_safety_banner
from audio_musical_road.web.schemas import AdvisorNote, AdvisorResponse


def advise_melody(melody: Melody, speed_kmh: float) -> AdvisorResponse:
    """Analyze repetition-distance feasibility at ``speed_kmh``.

    Args:
        melody: Melody whose event pitches are measured in hertz.
        speed_kmh: Requested vehicle speed in kilometres per hour.

    Returns:
        A read-only report with repetition distances in millimetres.
    """
    speed_m_s = speed_kmh / 3.6
    parameters = DesignParameters(
        target_speed_m_s=speed_m_s,
        groove_width_m=0.024,
        groove_depth_m=0.004,
        road_length_budget_m=None,
    )
    min_rep_m = parameters.min_repetition_distance_m
    max_pitch_hz = max(event.pitch_hz for event in melody.events)
    event_results: list[AdvisorNote] = []

    for event in melody.events:
        repetition_distance_mm = speed_m_s / event.pitch_hz * 1000
        if repetition_distance_mm < min_rep_m * 1000:
            status = "violation"
        elif repetition_distance_mm < (min_rep_m + parameters.tight_tolerance_margin_m) * 1000:
            status = "warning"
        else:
            status = "ok"
        event_results.append(
            AdvisorNote(
                event_id=event.id,
                pitch_hz=event.pitch_hz,
                repetition_distance_mm=repetition_distance_mm,
                status=status,
            )
        )

    speed_violation: str | None = None
    if speed_m_s < parameters.speed_min_m_s:
        speed_violation = (
            f"speed_in_range: {speed_kmh:g} km/h is below the "
            f"{parameters.speed_min_m_s * 3.6:g} km/h minimum; increase the speed."
        )
    elif speed_m_s > parameters.speed_max_m_s:
        speed_violation = (
            f"speed_in_range: {speed_kmh:g} km/h is above the "
            f"{parameters.speed_max_m_s * 3.6:g} km/h maximum; reduce the speed."
        )

    suggested_semitone_shift: int | None = None
    if any(note.status == "violation" for note in event_results):
        for semitones in range(-1, -25, -1):
            factor = 2 ** (semitones / 12)
            if all(speed_m_s / (event.pitch_hz * factor) >= min_rep_m for event in melody.events):
                suggested_semitone_shift = semitones
                break

    required_speed_m_s = max(min_rep_m * max_pitch_hz, parameters.speed_min_m_s)
    suggested_speed_kmh = (
        required_speed_m_s * 3.6 if required_speed_m_s <= parameters.speed_max_m_s else None
    )
    feasible = speed_violation is None and all(note.status != "violation" for note in event_results)

    return AdvisorResponse(
        speed_kmh=speed_kmh,
        feasible=feasible,
        notes=event_results,
        max_pitch_hz=max_pitch_hz,
        min_repetition_distance_mm=min(note.repetition_distance_mm for note in event_results),
        speed_violation=speed_violation,
        suggested_semitone_shift=suggested_semitone_shift,
        suggested_speed_kmh=suggested_speed_kmh,
        safety_notice=get_safety_banner(),
    )
