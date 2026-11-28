from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any


@dataclass(frozen=True)
class TransformationEntry:
    """A single transformation applied during optimization.

    Attributes:
        transform_type: Type of transformation ("octave_shift", "duration_scale", "note_drop").
        event_id: ID of the event that was transformed.
        parameter: Parameter that was changed ("midi_note", "duration_s", "removed").
        original_value: Original value before transformation (None for note_drop).
        new_value: New value after transformation (None for note_drop).
        reason: Human-readable explanation of why this transformation was applied.
        rule_triggered: Name of the constraint rule that motivated this change.
    """

    transform_type: str
    event_id: str
    parameter: str
    original_value: float | int | None
    new_value: float | int | None
    reason: str
    rule_triggered: str

    def to_dict(self) -> dict[str, Any]:
        """Convert to a JSON-serializable dictionary."""
        return asdict(self)


@dataclass(frozen=True)
class TransformationLog:
    """Complete log of transformations applied during optimization.

    Attributes:
        entries: Tuple of TransformationEntry in chronological order.
        initial_hard_failures: Number of hard constraint failures before optimization.
        final_hard_failures: Number of hard constraint failures after optimization.
        rejections: Tuple of rejected TransformationEntry (attempts that did not improve).
    """

    entries: tuple[TransformationEntry, ...]
    initial_hard_failures: int
    final_hard_failures: int
    rejections: tuple[TransformationEntry, ...] = ()

    @property
    def applied(self) -> bool:
        """Return True if any transformations were applied."""
        return len(self.entries) > 0

    def to_dict(self) -> dict[str, Any]:
        """Convert to a JSON-serializable dictionary."""
        return {
            "entries": [entry.to_dict() for entry in self.entries],
            "rejections": [entry.to_dict() for entry in self.rejections],
            "initial_hard_failures": self.initial_hard_failures,
            "final_hard_failures": self.final_hard_failures,
        }
