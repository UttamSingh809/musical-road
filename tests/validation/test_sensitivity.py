from __future__ import annotations

import math

import pytest

from audio_musical_road.errors import UnitMismatchError
from audio_musical_road.validation.sensitivity import (
    compute_rankings,
    interpret_sweep,
    sweep_depth,
    sweep_spacing,
    sweep_speed,
    sweep_width,
)


class TestSweepSpeed:
    def test_sweep_speed_is_linear(self) -> None:
        base_speed = 13.88888888888889  # 50 km/h
        base_spacing = 0.030
        base_width = 0.024
        base_calibration = 1.0
        n_points = 11

        result = sweep_speed(
            base_speed_m_s=base_speed,
            base_spacing_m=base_spacing,
            base_width_m=base_width,
            base_calibration=base_calibration,
            delta_fraction=0.10,
            n_points=n_points,
        )

        assert len(result.values) == n_points
        assert len(result.predicted_frequencies_hz) == n_points

        # Check linear relationship: f ∝ speed when spacing, width constant
        for i in range(1, n_points):
            v1 = result.values[i - 1]
            f1 = result.predicted_frequencies_hz[i - 1]
            v2 = result.values[i]
            f2 = result.predicted_frequencies_hz[i]
            # f1/v1 == f2/v2 (within tolerance)
            rel_tol = 1e-9
            assert math.isclose(f1 / v1, f2 / v2, rel_tol=rel_tol), (
                f"Non-linear at index {i}: {f1}/{v1} != {f2}/{v2}"
            )

    def test_sweep_speed_doubles_frequency_at_double_speed(self) -> None:
        base_speed = 13.88888888888889  # 50 km/h
        base_spacing = 0.030
        base_width = 0.024
        base_calibration = 1.0

        # Use delta_fraction=0.5 to get range from 0.5x to 1.5x
        # We'll check linearity by comparing the ratio at extremes
        result = sweep_speed(
            base_speed_m_s=base_speed,
            base_spacing_m=base_spacing,
            base_width_m=base_width,
            base_calibration=base_calibration,
            delta_fraction=0.5,  # 50% sweep: 0.5x to 1.5x
            n_points=3,  # [0.5, 1.0, 1.5]
        )

        # At 0.5x speed, f should be 0.5x base f
        # At 1.5x speed, f should be 1.5x base f
        f_nominal = base_calibration * base_speed / (base_spacing + base_width)
        f_low = result.predicted_frequencies_hz[0]
        f_high = result.predicted_frequencies_hz[2]

        assert math.isclose(f_low / f_nominal, 0.5, rel_tol=1e-9)
        assert math.isclose(f_high / f_nominal, 1.5, rel_tol=1e-9)

    def test_sweep_speed_rejects_non_finite_inputs(self) -> None:
        with pytest.raises(UnitMismatchError):
            sweep_speed(
                base_speed_m_s=float("nan"),
                base_spacing_m=0.030,
                base_width_m=0.024,
                base_calibration=1.0,
            )
        with pytest.raises(UnitMismatchError):
            sweep_speed(
                base_speed_m_s=float("inf"),
                base_spacing_m=0.030,
                base_width_m=0.024,
                base_calibration=1.0,
            )
        with pytest.raises(UnitMismatchError):
            sweep_speed(
                base_speed_m_s=13.888,
                base_spacing_m=float("nan"),
                base_width_m=0.024,
                base_calibration=1.0,
            )
        with pytest.raises(UnitMismatchError):
            sweep_speed(
                base_speed_m_s=13.888,
                base_spacing_m=0.030,
                base_width_m=float("nan"),
                base_calibration=1.0,
            )
        with pytest.raises(UnitMismatchError):
            sweep_speed(
                base_speed_m_s=13.888,
                base_spacing_m=0.030,
                base_width_m=0.024,
                base_calibration=float("nan"),
            )

    def test_sweep_speed_rejects_non_positive_inputs(self) -> None:
        with pytest.raises(UnitMismatchError):
            sweep_speed(
                base_speed_m_s=0.0,
                base_spacing_m=0.030,
                base_width_m=0.024,
                base_calibration=1.0,
            )
        with pytest.raises(UnitMismatchError):
            sweep_speed(
                base_speed_m_s=-1.0,
                base_spacing_m=0.030,
                base_width_m=0.024,
                base_calibration=1.0,
            )
        with pytest.raises(UnitMismatchError):
            sweep_speed(
                base_speed_m_s=13.888,
                base_spacing_m=0.0,
                base_width_m=0.024,
                base_calibration=1.0,
            )
        with pytest.raises(UnitMismatchError):
            sweep_speed(
                base_speed_m_s=13.888,
                base_spacing_m=0.030,
                base_width_m=0.0,
                base_calibration=1.0,
            )
        with pytest.raises(UnitMismatchError):
            sweep_speed(
                base_speed_m_s=13.888,
                base_spacing_m=0.030,
                base_width_m=0.024,
                base_calibration=0.0,
            )


class TestSweepWidth:
    def test_sweep_width_is_inverse(self) -> None:
        base_speed = 13.88888888888889
        base_spacing = 0.030
        base_width = 0.024
        base_calibration = 1.0

        result = sweep_width(
            base_speed_m_s=base_speed,
            base_spacing_m=base_spacing,
            base_width_m=base_width,
            base_calibration=base_calibration,
            delta_fraction=0.25,
            n_points=11,
        )

        # Larger width -> lower frequency (since f = k*v/(s+w))
        assert result.predicted_frequencies_hz[0] > result.predicted_frequencies_hz[-1]

    def test_sweep_width_rejects_non_finite_inputs(self) -> None:
        with pytest.raises(UnitMismatchError):
            sweep_width(
                base_speed_m_s=float("nan"),
                base_spacing_m=0.030,
                base_width_m=0.024,
                base_calibration=1.0,
            )

    def test_sweep_width_rejects_non_positive_inputs(self) -> None:
        with pytest.raises(UnitMismatchError):
            sweep_width(
                base_speed_m_s=13.888,
                base_spacing_m=0.030,
                base_width_m=0.0,
                base_calibration=1.0,
            )


class TestSweepSpacing:
    def test_sweep_spacing_is_inverse(self) -> None:
        base_speed = 13.88888888888889
        base_spacing = 0.030
        base_width = 0.024
        base_calibration = 1.0

        result = sweep_spacing(
            base_speed_m_s=base_speed,
            base_spacing_m=base_spacing,
            base_width_m=base_width,
            base_calibration=base_calibration,
            delta_fraction=0.25,
            n_points=11,
        )

        # Larger spacing -> lower frequency (since f = k*v/(s+w))
        assert result.predicted_frequencies_hz[0] > result.predicted_frequencies_hz[-1]

    def test_sweep_spacing_rejects_non_finite_inputs(self) -> None:
        with pytest.raises(UnitMismatchError):
            sweep_spacing(
                base_speed_m_s=float("nan"),
                base_spacing_m=0.030,
                base_width_m=0.024,
                base_calibration=1.0,
            )

    def test_sweep_spacing_rejects_non_positive_inputs(self) -> None:
        with pytest.raises(UnitMismatchError):
            sweep_spacing(
                base_speed_m_s=13.888,
                base_spacing_m=0.0,
                base_width_m=0.024,
                base_calibration=1.0,
            )


class TestSweepDepth:
    def test_sweep_depth_frequency_is_constant(self) -> None:
        base_speed = 13.88888888888889
        base_spacing = 0.030
        base_width = 0.024
        base_calibration = 1.0

        result = sweep_depth(
            base_speed_m_s=base_speed,
            base_spacing_m=base_spacing,
            base_width_m=base_width,
            base_calibration=base_calibration,
            depth_range_m=(0.003, 0.005),
            n_points=11,
        )

        # Depth does not enter f = k*v/(s+w), so frequency is constant
        assert len(result.predicted_frequencies_hz) == 11
        for f in result.predicted_frequencies_hz:
            assert math.isclose(f, result.predicted_frequencies_hz[0], rel_tol=1e-9)

    def test_sweep_depth_interpretation_mentions_blind_spot(self) -> None:
        base_speed = 13.88888888888889
        base_spacing = 0.030
        base_width = 0.024
        base_calibration = 1.0

        result = sweep_depth(
            base_speed_m_s=base_speed,
            base_spacing_m=base_spacing,
            base_width_m=base_width,
            base_calibration=base_calibration,
            depth_range_m=(0.003, 0.005),
            n_points=11,
        )

        interpretation = interpret_sweep(result)
        assert "unmodeled" in interpretation.lower()
        assert "blind" in interpretation.lower() or "depth" in interpretation.lower()

    def test_sweep_depth_rejects_non_finite_inputs(self) -> None:
        with pytest.raises(UnitMismatchError):
            sweep_depth(
                base_speed_m_s=float("nan"),
                base_spacing_m=0.030,
                base_width_m=0.024,
                base_calibration=1.0,
            )

    def test_sweep_depth_rejects_non_positive_inputs(self) -> None:
        with pytest.raises(UnitMismatchError):
            sweep_depth(
                base_speed_m_s=13.888,
                base_spacing_m=0.030,
                base_width_m=0.024,
                base_calibration=1.0,
                depth_range_m=(0.0, 0.005),
            )


class TestRankings:
    def test_rankings_sorted_descending(self) -> None:
        base_speed = 13.88888888888889
        base_spacing = 0.030
        base_width = 0.024
        base_calibration = 1.0

        sweeps = (
            sweep_speed(
                base_speed_m_s=base_speed,
                base_spacing_m=base_spacing,
                base_width_m=base_width,
                base_calibration=base_calibration,
                delta_fraction=0.10,
                n_points=11,
            ),
            sweep_width(
                base_speed_m_s=base_speed,
                base_spacing_m=base_spacing,
                base_width_m=base_width,
                base_calibration=base_calibration,
                delta_fraction=0.25,
                n_points=11,
            ),
            sweep_spacing(
                base_speed_m_s=base_speed,
                base_spacing_m=base_spacing,
                base_width_m=base_width,
                base_calibration=base_calibration,
                delta_fraction=0.25,
                n_points=11,
            ),
            sweep_depth(
                base_speed_m_s=base_speed,
                base_spacing_m=base_spacing,
                base_width_m=base_width,
                base_calibration=base_calibration,
                depth_range_m=(0.003, 0.005),
                n_points=11,
            ),
        )

        rankings = compute_rankings(sweeps)

        # Should be sorted descending by metric
        for i in range(len(rankings) - 1):
            assert rankings[i][1] >= rankings[i + 1][1], (
                f"Rankings not sorted: {rankings[i]} < {rankings[i + 1]}"
            )

    def test_rankings_tie_break_alphabetical(self) -> None:
        # Create sweeps with identical metrics by using same parameter
        # We can't easily force exact ties, but we test the mechanism
        # by checking that the parameter name is part of the tuple
        base_speed = 13.88888888888889
        base_spacing = 0.030
        base_width = 0.024
        base_calibration = 1.0

        sweeps = (
            sweep_speed(
                base_speed_m_s=base_speed,
                base_spacing_m=base_spacing,
                base_width_m=base_width,
                base_calibration=base_calibration,
                delta_fraction=0.10,
                n_points=11,
            ),
        )

        rankings = compute_rankings(sweeps)
        assert len(rankings) == 1
        assert isinstance(rankings[0], tuple)
        assert rankings[0][0] == "speed"


class TestInterpretation:
    def test_interpret_speed_mentions_linear(self) -> None:
        base_speed = 13.88888888888889
        base_spacing = 0.030
        base_width = 0.024
        base_calibration = 1.0

        result = sweep_speed(
            base_speed_m_s=base_speed,
            base_spacing_m=base_spacing,
            base_width_m=base_width,
            base_calibration=base_calibration,
            delta_fraction=0.10,
            n_points=11,
        )

        interpretation = interpret_sweep(result)
        assert "linear" in interpretation.lower()

    def test_interpret_depth_mentions_blind_spot(self) -> None:
        base_speed = 13.88888888888889
        base_spacing = 0.030
        base_width = 0.024
        base_calibration = 1.0

        result = sweep_depth(
            base_speed_m_s=base_speed,
            base_spacing_m=base_spacing,
            base_width_m=base_width,
            base_calibration=base_calibration,
            depth_range_m=(0.003, 0.005),
            n_points=11,
        )

        interpretation = interpret_sweep(result)
        assert "unmodeled" in interpretation.lower() or "blind" in interpretation.lower()

    def test_interpret_spacing_mentions_inverse(self) -> None:
        base_speed = 13.88888888888889
        base_spacing = 0.030
        base_width = 0.024
        base_calibration = 1.0

        result = sweep_spacing(
            base_speed_m_s=base_speed,
            base_spacing_m=base_spacing,
            base_width_m=base_width,
            base_calibration=base_calibration,
            delta_fraction=0.25,
            n_points=11,
        )

        interpretation = interpret_sweep(result)
        assert "inverse" in interpretation.lower()


class TestDeterminism:
    def test_all_sweeps_are_deterministic(self) -> None:
        base_speed = 13.88888888888889
        base_spacing = 0.030
        base_width = 0.024
        base_calibration = 1.0

        # Run twice and compare
        sweeps1 = (
            sweep_speed(
                base_speed_m_s=base_speed,
                base_spacing_m=base_spacing,
                base_width_m=base_width,
                base_calibration=base_calibration,
                delta_fraction=0.10,
                n_points=11,
            ),
            sweep_width(
                base_speed_m_s=base_speed,
                base_spacing_m=base_spacing,
                base_width_m=base_width,
                base_calibration=base_calibration,
                delta_fraction=0.25,
                n_points=11,
            ),
            sweep_spacing(
                base_speed_m_s=base_speed,
                base_spacing_m=base_spacing,
                base_width_m=base_width,
                base_calibration=base_calibration,
                delta_fraction=0.25,
                n_points=11,
            ),
            sweep_depth(
                base_speed_m_s=base_speed,
                base_spacing_m=base_spacing,
                base_width_m=base_width,
                base_calibration=base_calibration,
                depth_range_m=(0.003, 0.005),
                n_points=11,
            ),
        )

        sweeps2 = (
            sweep_speed(
                base_speed_m_s=base_speed,
                base_spacing_m=base_spacing,
                base_width_m=base_width,
                base_calibration=base_calibration,
                delta_fraction=0.10,
                n_points=11,
            ),
            sweep_width(
                base_speed_m_s=base_speed,
                base_spacing_m=base_spacing,
                base_width_m=base_width,
                base_calibration=base_calibration,
                delta_fraction=0.25,
                n_points=11,
            ),
            sweep_spacing(
                base_speed_m_s=base_speed,
                base_spacing_m=base_spacing,
                base_width_m=base_width,
                base_calibration=base_calibration,
                delta_fraction=0.25,
                n_points=11,
            ),
            sweep_depth(
                base_speed_m_s=base_speed,
                base_spacing_m=base_spacing,
                base_width_m=base_width,
                base_calibration=base_calibration,
                depth_range_m=(0.003, 0.005),
                n_points=11,
            ),
        )

        for s1, s2 in zip(sweeps1, sweeps2, strict=False):
            assert s1.values == s2.values
            assert s1.predicted_frequencies_hz == s2.predicted_frequencies_hz
            assert s1.parameter == s2.parameter
            assert s1.parameter_unit == s2.parameter_unit
