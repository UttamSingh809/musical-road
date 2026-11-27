from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class MusicalEvent(BaseModel):
    """A single musical event (note or rest) with timing and pitch.

    All physical quantities use SI units: pitch in Hz, time in seconds.
    """

    model_config = ConfigDict(frozen=True, extra="forbid", validate_assignment=False)

    id: str = Field(
        ...,
        min_length=1,
        max_length=64,
        description="Unique event identifier (non-empty, <= 64 chars)",
    )
    source: Literal["manual", "transcribed", "imported"] = Field(
        ...,
        description="Origin of this event: manual entry, transcription, or import",
    )
    pitch_hz: float = Field(
        ...,
        gt=0,
        allow_inf_nan=False,
        description="Fundamental frequency in Hertz (must be positive and finite)",
    )
    midi_note: int | None = Field(
        default=None,
        ge=0,
        le=127,
        description="MIDI note number (0-127) if available, else None",
    )
    start_time_s: float = Field(
        ...,
        ge=0,
        allow_inf_nan=False,
        description="Note onset time in seconds (must be non-negative and finite)",
    )
    duration_s: float = Field(
        ...,
        gt=0,
        allow_inf_nan=False,
        description="Note duration in seconds (must be positive and finite)",
    )
    confidence: float = Field(
        ...,
        ge=0,
        le=1,
        description="Confidence score in [0, 1]",
    )
    voicing_flag: bool = Field(
        ...,
        description="Whether the frame is voiced (True) or unvoiced/rest (False)",
    )
    edited_by_user: bool = Field(
        ...,
        description="Whether this event was manually edited by a human",
    )


class PreprocessingStep(BaseModel):
    """A single preprocessing step applied during ingestion/transcription."""

    model_config = ConfigDict(frozen=True, extra="forbid", validate_assignment=False)

    name: str = Field(
        ...,
        min_length=1,
        description="Name of the preprocessing step (e.g., 'resample', 'trim_silence')",
    )
    timestamp_utc: datetime = Field(
        ...,
        description="UTC timestamp when this step was applied",
    )
    details: dict[str, str | int | float | bool] = Field(
        default_factory=dict,
        description="Additional parameters or metadata for this step",
    )


class Melody(BaseModel):
    """A complete monophonic melody with events and preprocessing history.

    Enforces monophonic invariant: no temporal overlap between events.
    """

    model_config = ConfigDict(frozen=True, extra="forbid", validate_assignment=False)

    schema_version: Literal["1.0"] = Field(
        default="1.0",
        description="Melody schema version for forward compatibility",
    )
    melody_id: str = Field(
        ...,
        min_length=1,
        description="Unique melody identifier (non-empty)",
    )
    source: Literal["manual", "transcribed", "imported"] = Field(
        ...,
        description="Overall source of the melody",
    )
    events: list[MusicalEvent] = Field(
        ...,
        min_length=1,
        description="Sequence of musical events (must be non-empty)",
    )
    preprocessing_log: list[PreprocessingStep] = Field(
        default_factory=list,
        description="Chronological log of preprocessing steps applied",
    )

    @model_validator(mode="after")
    def validate_monophonic_and_order(self) -> Melody:
        """Validate monotonic start times and no temporal overlap.

        Also validates MIDI/pitch consistency when both are present.
        """
        # Check non-decreasing start times and no overlap
        for i, event in enumerate(self.events):
            if i > 0:
                prev = self.events[i - 1]
                if event.start_time_s < prev.start_time_s:
                    raise ValueError(
                        f"Event {event.id} start_time_s {event.start_time_s} < "
                        f"previous event {prev.id} start_time_s {prev.start_time_s} — "
                        f"events must be sorted by start_time_s"
                    )
                # No temporal overlap: end of prev <= start of current
                prev_end = prev.start_time_s + prev.duration_s
                if prev_end > event.start_time_s:
                    raise ValueError(
                        f"Temporal overlap: event {prev.id} ends at {prev_end:.6f} s "
                        f"but event {event.id} starts at {event.start_time_s:.6f} s — "
                        f"monophonic melodies cannot have overlapping notes"
                    )

            # Validate MIDI/pitch consistency if midi_note is set
            if event.midi_note is not None:
                from audio_musical_road.melody.pitch import midi_to_hz

                expected_hz = midi_to_hz(event.midi_note)
                if abs(event.pitch_hz - expected_hz) > 0.01:
                    raise ValueError(
                        f"MIDI/pitch mismatch for event {event.id}: "
                        f"midi_note={event.midi_note} implies {expected_hz:.6f} Hz "
                        f"but pitch_hz={event.pitch_hz:.6f} Hz \u2014 "
                        f"difference {abs(event.pitch_hz - expected_hz):.6f} Hz "
                        f"exceeds 0.01 Hz tolerance"
                    )

        return self
