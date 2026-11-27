from __future__ import annotations

import pytest

from audio_musical_road.physics.calibration import CalibrationParameters


def test_default_factor_is_one() -> None:
    """Test that default calibration factor is 1.0."""
    params = CalibrationParameters()
    assert params.factor == 1.0
    assert params.source == "default"
    assert params.notes is None


def test_factor_must_be_positive() -> None:
    """Test that calibration factor must be positive."""
    with pytest.raises(ValueError, match="Input should be greater than 0"):
        CalibrationParameters(factor=0.0)

    with pytest.raises(ValueError, match="Input should be greater than 0"):
        CalibrationParameters(factor=-1.0)


def test_factor_must_be_finite() -> None:
    """Test that calibration factor must be finite."""
    with pytest.raises(ValueError, match="Input should be a finite number"):
        CalibrationParameters(factor=float("nan"))

    with pytest.raises(ValueError, match="Input should be a finite number"):
        CalibrationParameters(factor=float("inf"))

    with pytest.raises(ValueError, match="Input should be a finite number"):
        CalibrationParameters(factor=float("-inf"))


def test_source_must_be_non_empty() -> None:
    """Test that source must be non-empty."""
    with pytest.raises(ValueError, match="String should have at least 1 character"):
        CalibrationParameters(source="")

    # Valid non-empty source
    params = CalibrationParameters(source="custom")
    assert params.source == "custom"
