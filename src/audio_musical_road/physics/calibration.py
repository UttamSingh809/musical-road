from __future__ import annotations

from typing import Final

from pydantic import BaseModel, ConfigDict, Field

DEFAULT_CALIBRATION_FACTOR: Final[float] = 1.0
"""Default dimensionless calibration factor k.

The effective frequency is f_effective = k * v / (s + w).
Changing k is a calibration event that must be logged per CLAUDE.md.
"""


class CalibrationParameters(BaseModel):
    """Calibration parameters for the physics model.

    Attributes:
        factor: Dimensionless calibration factor k (default 1.0).
                Must be positive and finite.
        source: Source of the calibration (e.g., "default", "paper_xyz").
                Non-empty string.
        notes: Optional free-form notes about this calibration.
    """

    model_config = ConfigDict(frozen=True, extra="forbid", validate_assignment=False)

    factor: float = Field(
        default=DEFAULT_CALIBRATION_FACTOR,
        gt=0,
        allow_inf_nan=False,
        description="Dimensionless calibration factor k (must be positive and finite)",
    )
    source: str = Field(
        default="default",
        min_length=1,
        description="Source of the calibration (non-empty)",
    )
    notes: str | None = Field(
        default=None,
        description="Optional free-form notes about this calibration",
    )
