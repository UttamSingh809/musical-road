from __future__ import annotations

from pathlib import Path


class MusicalRoadError(Exception):
    """Base exception for all Audio-to-Musical-Road errors."""

    pass


class UnitMismatchError(MusicalRoadError):
    """Raised when a quantity has an unexpected unit."""

    def __init__(self, quantity: str, expected_unit: str, got_unit: str) -> None:
        self.quantity = quantity
        self.expected_unit = expected_unit
        self.got_unit = got_unit
        super().__init__(
            f"Unit mismatch for {quantity}: expected {expected_unit}, got {got_unit} — "
            f"ensure inputs carry correct unit suffix and are finite"
        )


class InfeasibleFrequencyError(MusicalRoadError):
    """Raised when target frequency requires non-positive spacing."""

    def __init__(self, frequency_hz: float, speed_m_s: float, width_m: float) -> None:
        self.frequency_hz = frequency_hz
        self.speed_m_s = speed_m_s
        self.width_m = width_m
        spacing_m = speed_m_s / frequency_hz - width_m
        super().__init__(
            f"Infeasible frequency: {frequency_hz} Hz at {speed_m_s} m/s with "
            f"width {width_m} m requires spacing {spacing_m:.6f} m <= 0 — "
            f"raise speed or reduce groove width"
        )


class NoteTooShortError(MusicalRoadError):
    """Raised when a note contains zero complete grooves."""

    def __init__(
        self,
        note_id: str,
        duration_s: float,
        length_m: float,
        repetition_distance_m: float,
    ) -> None:
        self.note_id = note_id
        self.duration_s = duration_s
        self.length_m = length_m
        self.repetition_distance_m = repetition_distance_m
        super().__init__(
            f"Note too short: {note_id} duration {duration_s} s yields "
            f"length {length_m:.6f} m < repetition distance {repetition_distance_m:.6f} m "
            f"(0 grooves) — lengthen note or raise speed"
        )


class BudgetExceededError(MusicalRoadError):
    """Raised when total chainage exceeds the road length budget."""

    def __init__(self, required_m: float, budget_m: float) -> None:
        self.required_m = required_m
        self.budget_m = budget_m
        super().__init__(
            f"Budget exceeded: required {required_m:.3f} m > budget {budget_m:.3f} m — "
            f"apply octave shift, duration compression, note drop, or speed change"
        )


class ConstraintViolationError(MusicalRoadError):
    """Raised when a hard constraint is violated."""

    def __init__(self, rule_name: str, offending_value: float, limit: float) -> None:
        self.rule_name = rule_name
        self.offending_value = offending_value
        self.limit = limit
        super().__init__(
            f"Constraint violated: {rule_name} value {offending_value:.6f} exceeds "
            f"limit {limit:.6f} — adjust melody or parameters"
        )


class TranscriptionConfidenceError(MusicalRoadError):
    """Raised when transcription confidence is below threshold."""

    def __init__(self, event_id: str, confidence: float, threshold: float) -> None:
        self.event_id = event_id
        self.confidence = confidence
        self.threshold = threshold
        super().__init__(
            f"Transcription confidence too low: {event_id} confidence {confidence:.3f} "
            f"< threshold {threshold:.3f} — review or re-transcribe"
        )


class ReproducibilityError(MusicalRoadError):
    """Raised when a reproduction check fails."""

    def __init__(self, what: str, expected_hash: str, got_hash: str) -> None:
        self.what = what
        self.expected_hash = expected_hash
        self.got_hash = got_hash
        super().__init__(
            f"Reproducibility failure: {what} hash mismatch — "
            f"expected {expected_hash}, got {got_hash}"
        )


class MissingFileError(MusicalRoadError):
    """Raised when a required file for reproduction is missing."""

    def __init__(self, path: Path) -> None:
        self.path = path
        super().__init__(
            f"Missing file required for reproduction: {path} — "
            f"ensure all referenced files exist"
        )


class UnresolvableError(MusicalRoadError):
    """Raised when the optimizer cannot proceed due to malformed inputs."""

    def __init__(self, reason: str) -> None:
        self.reason = reason
        super().__init__(f"Unresolvable: {reason}")


__all__ = [
    "BudgetExceededError",
    "ConstraintViolationError",
    "InfeasibleFrequencyError",
    "MissingFileError",
    "MusicalRoadError",
    "NoteTooShortError",
    "ReproducibilityError",
    "TranscriptionConfidenceError",
    "UnitMismatchError",
    "UnresolvableError",
]
