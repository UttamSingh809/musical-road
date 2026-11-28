from __future__ import annotations

import math
from dataclasses import is_dataclass

import pytest

from audio_musical_road.errors import MusicalRoadError
from audio_musical_road.geometry.grooves import Groove
from audio_musical_road.geometry.layout import Layout, Segment
from audio_musical_road.melody.schemas import MusicalEvent
from audio_musical_road.validation.uncertainty import (
    propagate_over_layout,
    propagate_uncertainty,
)


class TestPropagateUncertainty:
    def test_propagate_with_zero_sigmas_raises(self) -> None:
        with pytest.raises(MusicalRoadError, match="All input sigmas are zero"):
            propagate_uncertainty(
                speed_m_s=13.888,
                sigma_speed_m_s=0.0,
                spacing_m=0.030,
                sigma_spacing_m=0.0,
                width_m=0.024,
                sigma_width_m=0.0,
                calibration_factor=1.0,
                sigma_calibration=0.0,
            )

    def test_propagate_with_only_speed_sigma(self) -> None:
        result = propagate_uncertainty(
            speed_m_s=13.888,
            sigma_speed_m_s=0.1,
            spacing_m=0.030,
            sigma_spacing_m=0.0,
            width_m=0.024,
            sigma_width_m=0.0,
            calibration_factor=1.0,
            sigma_calibration=0.0,
        )

        # Speed is the only contributor, should be ~1.0
        assert math.isclose(result.contributions["speed"], 1.0, rel_tol=1e-9)
        assert result.contributions["spacing"] == 0.0
        assert result.contributions["width"] == 0.0
        assert result.contributions.get("calibration", 0.0) == 0.0

    def test_propagate_with_only_spacing_sigma(self) -> None:
        result = propagate_uncertainty(
            speed_m_s=13.888,
            sigma_speed_m_s=0.0,
            spacing_m=0.030,
            sigma_spacing_m=0.001,
            width_m=0.024,
            sigma_width_m=0.0,
            calibration_factor=1.0,
            sigma_calibration=0.0,
        )

        assert math.isclose(result.contributions["spacing"], 1.0, rel_tol=1e-9)
        assert result.contributions["speed"] == 0.0
        assert result.contributions["width"] == 0.0
        assert result.contributions.get("calibration", 0.0) == 0.0

    def test_propagate_with_only_width_sigma(self) -> None:
        result = propagate_uncertainty(
            speed_m_s=13.888,
            sigma_speed_m_s=0.0,
            spacing_m=0.030,
            sigma_spacing_m=0.0,
            width_m=0.024,
            sigma_width_m=0.001,
            calibration_factor=1.0,
            sigma_calibration=0.0,
        )

        assert math.isclose(result.contributions["width"], 1.0, rel_tol=1e-9)
        assert result.contributions["speed"] == 0.0
        assert result.contributions["spacing"] == 0.0
        assert result.contributions.get("calibration", 0.0) == 0.0

    def test_propagate_contributions_sum_to_one(self) -> None:
        result = propagate_uncertainty(
            speed_m_s=13.888,
            sigma_speed_m_s=0.1,
            spacing_m=0.030,
            sigma_spacing_m=0.001,
            width_m=0.024,
            sigma_width_m=0.001,
            calibration_factor=1.0,
            sigma_calibration=0.0,
        )

        total = sum(result.contributions.values())
        assert math.isclose(total, 1.0, rel_tol=1e-9)

    def test_propagate_assumptions_include_calibration_exact(self) -> None:
        result = propagate_uncertainty(
            speed_m_s=13.888,
            sigma_speed_m_s=0.1,
            spacing_m=0.030,
            sigma_spacing_m=0.001,
            width_m=0.024,
            sigma_width_m=0.001,
            calibration_factor=1.0,
            sigma_calibration=0.0,
        )

        assumptions_str = " ".join(result.assumptions)
        assert "calibration factor treated as exact" in assumptions_str.lower()

    def test_propagate_assumptions_include_first_order(self) -> None:
        result = propagate_uncertainty(
            speed_m_s=13.888,
            sigma_speed_m_s=0.1,
            spacing_m=0.030,
            sigma_spacing_m=0.001,
            width_m=0.024,
            sigma_width_m=0.001,
            calibration_factor=1.0,
            sigma_calibration=0.0,
        )

        assumptions_str = " ".join(result.assumptions)
        assert "first-order" in assumptions_str.lower()

    def test_propagate_bounds_are_symmetric(self) -> None:
        result = propagate_uncertainty(
            speed_m_s=13.888,
            sigma_speed_m_s=0.1,
            spacing_m=0.030,
            sigma_spacing_m=0.001,
            width_m=0.024,
            sigma_width_m=0.001,
            calibration_factor=1.0,
            sigma_calibration=0.0,
        )

        # 1-sigma bounds should be symmetric around nominal
        diff_lower = result.nominal_frequency_hz - result.lower_hz
        diff_upper = result.upper_hz - result.nominal_frequency_hz
        assert math.isclose(diff_lower, diff_upper, rel_tol=1e-9)

    def test_propagate_returns_frozen_dataclass(self) -> None:
        result = propagate_uncertainty(
            speed_m_s=13.888,
            sigma_speed_m_s=0.1,
            spacing_m=0.030,
            sigma_spacing_m=0.001,
            width_m=0.024,
            sigma_width_m=0.001,
            calibration_factor=1.0,
            sigma_calibration=0.0,
        )

        assert is_dataclass(result)
        assert result.__dataclass_params__.frozen

    def test_propagate_with_calibration_sigma(self) -> None:
        result = propagate_uncertainty(
            speed_m_s=13.888,
            sigma_speed_m_s=0.1,
            spacing_m=0.030,
            sigma_spacing_m=0.001,
            width_m=0.024,
            sigma_width_m=0.001,
            calibration_factor=1.0,
            sigma_calibration=0.01,
        )

        # Calibration should contribute when sigma_calibration > 0
        assert "calibration" in result.contributions
        assert result.contributions["calibration"] > 0

    def test_propagate_assumptions_when_calibration_not_exact(self) -> None:
        result = propagate_uncertainty(
            speed_m_s=13.888,
            sigma_speed_m_s=0.1,
            spacing_m=0.030,
            sigma_spacing_m=0.001,
            width_m=0.024,
            sigma_width_m=0.001,
            calibration_factor=1.0,
            sigma_calibration=0.01,
        )

        assumptions_str = " ".join(result.assumptions)
        # Should NOT say "calibration factor treated as exact"
        assert "calibration factor treated as exact" not in assumptions_str.lower()


class TestPropagateOverLayout:
    def test_propagate_over_layout_returns_one_per_note(self) -> None:
        # Create a simple layout with multiple notes
        segments = [
            Segment(
                segment_id="seg_0001",
                event=MusicalEvent(
                    id="note_1",
                    source="manual",
                    pitch_hz=440.0,
                    midi_note=69,
                    start_time_s=0.0,
                    duration_s=1.0,
                    confidence=1.0,
                    voicing_flag=True,
                    edited_by_user=False,
                ),
                start_chainage_m=0.0,
                end_chainage_m=10.0,
                spacing_m=0.030,
                repetition_distance_m=0.054,
                grooves=(
                    Groove(
                        chainage_m=1.0,
                        groove_width_m=0.024,
                        depth_m=0.004,
                        note_id="note_1",
                        predicted_frequency_hz=440.0,
                    ),
                    Groove(
                        chainage_m=2.0,
                        groove_width_m=0.024,
                        depth_m=0.004,
                        note_id="note_1",
                        predicted_frequency_hz=440.0,
                    ),
                ),
            ),
            Segment(
                segment_id="seg_0002",
                event=MusicalEvent(
                    id="note_2",
                    source="manual",
                    pitch_hz=493.88,
                    midi_note=71,
                    start_time_s=1.0,
                    duration_s=1.0,
                    confidence=1.0,
                    voicing_flag=True,
                    edited_by_user=False,
                ),
                start_chainage_m=10.0,
                end_chainage_m=20.0,
                spacing_m=0.027,
                repetition_distance_m=0.051,
                grooves=(
                    Groove(
                        chainage_m=11.0,
                        groove_width_m=0.024,
                        depth_m=0.004,
                        note_id="note_2",
                        predicted_frequency_hz=493.88,
                    ),
                ),
            ),
        ]

        layout = Layout(
            speed_m_s=13.888,
            groove_width_m=0.024,
            depth_m=0.004,
            calibration_factor=1.0,
            segments=tuple(segments),
            transitions=(),
            total_length_m=20.0,
        )

        results = propagate_over_layout(
            layout=layout,
            sigma_speed_m_s=0.1,
            sigma_width_m=0.001,
            sigma_depth_m=0.0001,
            sigma_spacing_m=0.001,
        )

        assert len(results) == 2  # One per segment/note
        assert results[0].nominal_frequency_hz > 0
        assert results[1].nominal_frequency_hz > 0

    def test_propagate_over_layout_depth_assumption_recorded(self) -> None:
        segments = [
            Segment(
                segment_id="seg_0001",
                event=MusicalEvent(
                    id="note_1",
                    source="manual",
                    pitch_hz=440.0,
                    midi_note=69,
                    start_time_s=0.0,
                    duration_s=1.0,
                    confidence=1.0,
                    voicing_flag=True,
                    edited_by_user=False,
                ),
                start_chainage_m=0.0,
                end_chainage_m=10.0,
                spacing_m=0.030,
                repetition_distance_m=0.054,
                grooves=(
                    Groove(
                        chainage_m=1.0,
                        groove_width_m=0.024,
                        depth_m=0.004,
                        note_id="note_1",
                        predicted_frequency_hz=440.0,
                    ),
                ),
            ),
        ]

        layout = Layout(
            speed_m_s=13.888,
            groove_width_m=0.024,
            depth_m=0.004,
            calibration_factor=1.0,
            segments=tuple(segments),
            transitions=(),
            total_length_m=10.0,
        )

        results = propagate_over_layout(
            layout=layout,
            sigma_speed_m_s=0.1,
            sigma_width_m=0.001,
            sigma_depth_m=0.0001,
            sigma_spacing_m=0.001,
        )

        for r in results:
            assumptions_str = " ".join(r.assumptions)
            assert "depth" in assumptions_str.lower()
            assert (
                "unmodeled" in assumptions_str.lower() or "not modeled" in assumptions_str.lower()
            )
