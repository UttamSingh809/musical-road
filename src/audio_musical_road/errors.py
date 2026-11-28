from __future__ import annotations

from pathlib import Path
from typing import Any


class MusicalRoadError(Exception):
    """Base exception for all Audio-to-Musical-Road errors.

    Exit code: 1 (unless a subclass specifies otherwise).
    """

    @property
    def structured_args(self) -> dict[str, Any]:
        """Return structured arguments for CLI formatting."""
        return {}

    @property
    def remedy(self) -> str | None:
        """Return a human-readable remedy suggestion."""
        return None


class UnitMismatchError(MusicalRoadError):
    """Raised when a quantity has an unexpected unit.

    Exit code: 1
    """

    def __init__(self, quantity: str, expected_unit: str, got_unit: str) -> None:
        self.quantity = quantity
        self.expected_unit = expected_unit
        self.got_unit = got_unit
        super().__init__(
            f"Unit mismatch for {quantity}: expected {expected_unit}, got {got_unit} — "
            f"ensure inputs carry correct unit suffix and are finite"
        )

    @property
    def structured_args(self) -> dict[str, Any]:
        return {
            "quantity": self.quantity,
            "expected_unit": self.expected_unit,
            "got_unit": self.got_unit,
        }

    @property
    def remedy(self) -> str:
        return (
            f"Convert {self.quantity} to {self.expected_unit} before passing to the function. "
            f"Check that unit suffixes (_m, _s, _hz, _kg) are used correctly."
        )


class InfeasibleFrequencyError(MusicalRoadError):
    """Raised when target frequency requires non-positive spacing.

    Exit code: 1
    """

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

    @property
    def structured_args(self) -> dict[str, Any]:
        return {
            "frequency_hz": self.frequency_hz,
            "speed_m_s": self.speed_m_s,
            "width_m": self.width_m,
            "required_spacing_m": self.speed_m_s / self.frequency_hz - self.width_m,
        }

    @property
    def remedy(self) -> str:
        return (
            f"Increase vehicle speed (currently {self.speed_m_s:.2f} m/s) or decrease "
            f"groove width (currently {self.width_m:.6f} m) so that "
            f"speed/frequency > width. Required spacing: "
            f"{self.speed_m_s / self.frequency_hz - self.width_m:.6f} m."
        )


class NoteTooShortError(MusicalRoadError):
    """Raised when a note contains zero complete grooves.

    Exit code: 1
    """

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

    @property
    def structured_args(self) -> dict[str, Any]:
        return {
            "note_id": self.note_id,
            "duration_s": self.duration_s,
            "length_m": self.length_m,
            "repetition_distance_m": self.repetition_distance_m,
        }

    @property
    def remedy(self) -> str:
        return (
            f"Lengthen note {self.note_id} (currently {self.duration_s:.3f} s) or "
            f"increase vehicle speed so that the note length "
            f"({self.length_m:.6f} m) exceeds the repetition distance "
            f"({self.repetition_distance_m:.6f} m)."
        )


class BudgetExceededError(MusicalRoadError):
    """Raised when total chainage exceeds the road length budget.

    Exit code: 1
    """

    def __init__(self, required_m: float, budget_m: float) -> None:
        self.required_m = required_m
        self.budget_m = budget_m
        super().__init__(
            f"Budget exceeded: required {required_m:.3f} m > budget {budget_m:.3f} m — "
            f"apply octave shift, duration compression, note drop, or speed change"
        )

    @property
    def structured_args(self) -> dict[str, Any]:
        return {
            "required_m": self.required_m,
            "budget_m": self.budget_m,
            "excess_m": self.required_m - self.budget_m,
        }

    @property
    def remedy(self) -> str:
        return (
            f"Reduce required length ({self.required_m:.3f} m) to fit within budget "
            f"({self.budget_m:.3f} m). Options: apply octave shift, compress durations, "
            f"drop notes, or change target speed."
        )


class ConstraintViolationError(MusicalRoadError):
    """Raised when a hard constraint is violated.

    Exit code: 1
    """

    def __init__(self, rule_name: str, offending_value: float, limit: float) -> None:
        self.rule_name = rule_name
        self.offending_value = offending_value
        self.limit = limit
        super().__init__(
            f"Constraint violated: {rule_name} value {offending_value:.6f} exceeds "
            f"limit {limit:.6f} — adjust melody or parameters"
        )

    @property
    def structured_args(self) -> dict[str, Any]:
        return {
            "rule_name": self.rule_name,
            "offending_value": self.offending_value,
            "limit": self.limit,
        }

    @property
    def remedy(self) -> str:
        return (
            f"Adjust melody or design parameters so that {self.rule_name} "
            f"({self.offending_value:.6f}) does not exceed the limit ({self.limit:.6f})."
        )


class TranscriptionConfidenceError(MusicalRoadError):
    """Raised when transcription confidence is below threshold.

    Exit code: 1
    """

    def __init__(self, event_id: str, confidence: float, threshold: float) -> None:
        self.event_id = event_id
        self.confidence = confidence
        self.threshold = threshold
        super().__init__(
            f"Transcription confidence too low: {event_id} confidence {confidence:.3f} "
            f"< threshold {threshold:.3f} — review or re-transcribe"
        )

    @property
    def structured_args(self) -> dict[str, Any]:
        return {
            "event_id": self.event_id,
            "confidence": self.confidence,
            "threshold": self.threshold,
        }

    @property
    def remedy(self) -> str:
        return (
            f"Review transcription for event {self.event_id} (confidence "
            f"{self.confidence:.3f}). Consider re-transcribing with better audio "
            f"quality or manually correcting the pitch/duration."
        )


class ReproducibilityError(MusicalRoadError):
    """Raised when a reproduction check fails.

    Exit code: 1
    """

    def __init__(self, what: str, expected_hash: str, got_hash: str) -> None:
        self.what = what
        self.expected_hash = expected_hash
        self.got_hash = got_hash
        super().__init__(
            f"Reproducibility failure: {what} hash mismatch — "
            f"expected {expected_hash}, got {got_hash}"
        )

    @property
    def structured_args(self) -> dict[str, Any]:
        return {
            "what": self.what,
            "expected_hash": self.expected_hash,
            "got_hash": self.got_hash,
        }

    @property
    def remedy(self) -> str:
        return (
            f"Re-run the exact same command with the same inputs. Ensure no files "
            f"have been modified. The {self.what} hash changed from "
            f"{self.expected_hash[:12]} to {self.got_hash[:12]}."
        )


class MissingFileError(MusicalRoadError):
    """Raised when a required file for reproduction is missing.

    Exit code: 1
    """

    def __init__(self, path: Path) -> None:
        self.path = path
        super().__init__(
            f"Missing file required for reproduction: {path} — ensure all referenced files exist"
        )

    @property
    def structured_args(self) -> dict[str, Any]:
        return {
            "path": str(self.path),
        }

    @property
    def remedy(self) -> str:
        return (
            f"Restore the missing file at {self.path} or update the project.json "
            f"to reference the correct location."
        )


class ConfirmationRequiredError(MusicalRoadError):
    """Raised when a required confirmation (e.g., reviewer acknowledgment) is missing or invalid.

    Exit code: 1
    """

    def __init__(self, message: str) -> None:
        self.message = message
        super().__init__(f"ConfirmationRequiredError: {message}")

    @property
    def structured_args(self) -> dict[str, Any]:
        return {
            "message": self.message,
        }

    @property
    def remedy(self) -> str:
        return (
            "Provide a valid acknowledgment record via --acknowledgment <path>, "
            "or read docs/dxf-export.md for instructions on creating one."
        )


class UnresolvableError(MusicalRoadError):
    """Raised when the optimizer cannot proceed due to malformed inputs.

    Exit code: 1
    """

    def __init__(self, reason: str) -> None:
        self.reason = reason
        super().__init__(f"Unresolvable: {reason}")

    @property
    def structured_args(self) -> dict[str, Any]:
        return {
            "reason": self.reason,
        }

    @property
    def remedy(self) -> str:
        return (
            f"Fix the input issue: {self.reason}. Check that melody, design "
            f"parameters, and calibration are well-formed."
        )


class DoctorError(MusicalRoadError):
    """Raised when the environment check (`road doctor`) detects a problem.

    Exit code: 4
    """

    def __init__(self, check_name: str, message: str, remedy: str | None = None) -> None:
        self.check_name = check_name
        self._custom_remedy = remedy
        super().__init__(f"Doctor check failed [{check_name}]: {message}")

    @property
    def structured_args(self) -> dict[str, Any]:
        return {
            "check_name": self.check_name,
            "message": str(self),
        }

    @property
    def remedy(self) -> str:
        if self._custom_remedy:
            return self._custom_remedy
        return (
            f"Fix the environment issue reported by the '{self.check_name}' check. "
            f"Run 'road doctor --verbose' for details."
        )


class UnknownEstimatorError(MusicalRoadError):
    """Raised when an unknown pitch estimator is requested.

    Exit code: 1
    """

    def __init__(self, estimator_name: str, available: list[str]) -> None:
        self.estimator_name = estimator_name
        self.available = available
        super().__init__(
            f"Unknown estimator: '{estimator_name}'. Available: {', '.join(available)}"
        )

    @property
    def structured_args(self) -> dict[str, Any]:
        return {
            "estimator_name": self.estimator_name,
            "available": self.available,
        }

    @property
    def remedy(self) -> str:
        return (
            f"Use one of the available estimators: {', '.join(self.available)}. "
            f"'{self.estimator_name}' is not recognized."
        )


__all__ = [
    "BudgetExceededError",
    "ConstraintViolationError",
    "DoctorError",
    "InfeasibleFrequencyError",
    "MissingFileError",
    "MusicalRoadError",
    "NoteTooShortError",
    "ReproducibilityError",
    "TranscriptionConfidenceError",
    "UnitMismatchError",
    "UnknownEstimatorError",
    "UnresolvableError",
]
