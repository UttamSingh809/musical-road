from __future__ import annotations

import copy
from pathlib import Path

import pytest

from audio_musical_road.errors import UnitMismatchError
from audio_musical_road.geometry.layout import compile_layout
from audio_musical_road.melody.ingest import read_melody_csv
from audio_musical_road.physics.calibration import DEFAULT_CALIBRATION_FACTOR
from audio_musical_road.physics.units import (
    DEFAULT_GROOVE_DEPTH_M,
    DEFAULT_GROOVE_WIDTH_M,
    REFERENCE_SPEED_M_S,
)


def test_reference_melody_produces_10_segments() -> None:
    """Test that reference melody produces 10 segments."""
    melody = read_melody_csv(Path("examples/reference_melody.csv"))

    layout = compile_layout(
        melody=melody,
        speed_m_s=REFERENCE_SPEED_M_S,
        groove_width_m=DEFAULT_GROOVE_WIDTH_M,
        depth_m=DEFAULT_GROOVE_DEPTH_M,
        calibration_factor=DEFAULT_CALIBRATION_FACTOR,
    )

    assert len(layout.segments) == 10
    for i, segment in enumerate(layout.segments):
        assert segment.segment_id == f"seg_{i + 1:04d}"


def test_transitions_exist_between_all_adjacent_segments() -> None:
    """Test that transitions exist between all adjacent segments (9 for 10 segments)."""
    melody = read_melody_csv(Path("examples/reference_melody.csv"))

    layout = compile_layout(
        melody=melody,
        speed_m_s=REFERENCE_SPEED_M_S,
        groove_width_m=DEFAULT_GROOVE_WIDTH_M,
        depth_m=DEFAULT_GROOVE_DEPTH_M,
        calibration_factor=DEFAULT_CALIBRATION_FACTOR,
    )

    assert len(layout.transitions) == 9
    for i, transition in enumerate(layout.transitions):
        assert transition.from_segment_id == f"seg_{i + 1:04d}"
        assert transition.to_segment_id == f"seg_{i + 2:04d}"


def test_transition_length_ge_max_neighbour_repetition() -> None:
    """Test that transition length >= max of adjacent repetition distances."""
    melody = read_melody_csv(Path("examples/reference_melody.csv"))

    layout = compile_layout(
        melody=melody,
        speed_m_s=REFERENCE_SPEED_M_S,
        groove_width_m=DEFAULT_GROOVE_WIDTH_M,
        depth_m=DEFAULT_GROOVE_DEPTH_M,
        calibration_factor=DEFAULT_CALIBRATION_FACTOR,
    )

    for transition in layout.transitions:
        # Find the two adjacent segments
        from_seg = next(s for s in layout.segments if s.segment_id == transition.from_segment_id)
        to_seg = next(s for s in layout.segments if s.segment_id == transition.to_segment_id)
        max_rep = max(from_seg.repetition_distance_m, to_seg.repetition_distance_m)
        assert transition.length_m >= max_rep - 1e-9  # Allow tiny floating point tolerance


def test_segments_do_not_overlap_after_transition() -> None:
    """Test that segments don't overlap (transitions provide separation)."""
    melody = read_melody_csv(Path("examples/reference_melody.csv"))

    layout = compile_layout(
        melody=melody,
        speed_m_s=REFERENCE_SPEED_M_S,
        groove_width_m=DEFAULT_GROOVE_WIDTH_M,
        depth_m=DEFAULT_GROOVE_DEPTH_M,
        calibration_factor=DEFAULT_CALIBRATION_FACTOR,
    )

    # Check segments are in order with proper gaps
    prev_end = 0.0
    for segment in layout.segments:
        assert segment.start_chainage_m >= prev_end - 1e-9
        prev_end = segment.end_chainage_m

    # Check transitions are between segments
    for transition in layout.transitions:
        assert transition.start_chainage_m >= 0
        assert transition.end_chainage_m > transition.start_chainage_m


def test_total_length_matches_sum_of_segments_and_transitions() -> None:
    """Test that total_length_m equals sum of segment lengths + transition lengths."""
    melody = read_melody_csv(Path("examples/reference_melody.csv"))

    layout = compile_layout(
        melody=melody,
        speed_m_s=REFERENCE_SPEED_M_S,
        groove_width_m=DEFAULT_GROOVE_WIDTH_M,
        depth_m=DEFAULT_GROOVE_DEPTH_M,
        calibration_factor=DEFAULT_CALIBRATION_FACTOR,
    )

    sum_segments = sum(s.end_chainage_m - s.start_chainage_m for s in layout.segments)
    sum_transitions = sum(t.length_m for t in layout.transitions)
    expected_total = sum_segments + sum_transitions

    assert layout.total_length_m == pytest.approx(expected_total, rel=1e-9, abs=1e-9)


def test_layout_is_deterministic() -> None:
    """Test that compiling twice produces identical Layout."""
    melody = read_melody_csv(Path("examples/reference_melody.csv"))

    layout1 = compile_layout(
        melody=melody,
        speed_m_s=REFERENCE_SPEED_M_S,
        groove_width_m=DEFAULT_GROOVE_WIDTH_M,
        depth_m=DEFAULT_GROOVE_DEPTH_M,
        calibration_factor=DEFAULT_CALIBRATION_FACTOR,
    )
    layout2 = compile_layout(
        melody=melody,
        speed_m_s=REFERENCE_SPEED_M_S,
        groove_width_m=DEFAULT_GROOVE_WIDTH_M,
        depth_m=DEFAULT_GROOVE_DEPTH_M,
        calibration_factor=DEFAULT_CALIBRATION_FACTOR,
    )

    assert layout1 == layout2


def test_layout_does_not_mutate_input_melody() -> None:
    """Test that compile_layout does not mutate the input melody."""
    melody = read_melody_csv(Path("examples/reference_melody.csv"))
    melody_copy = copy.deepcopy(melody)

    compile_layout(
        melody=melody,
        speed_m_s=REFERENCE_SPEED_M_S,
        groove_width_m=DEFAULT_GROOVE_WIDTH_M,
        depth_m=DEFAULT_GROOVE_DEPTH_M,
        calibration_factor=DEFAULT_CALIBRATION_FACTOR,
    )

    assert melody == melody_copy


def test_first_segment_starts_at_zero() -> None:
    """Test that the first segment starts at chainage 0."""
    melody = read_melody_csv(Path("examples/reference_melody.csv"))

    layout = compile_layout(
        melody=melody,
        speed_m_s=REFERENCE_SPEED_M_S,
        groove_width_m=DEFAULT_GROOVE_WIDTH_M,
        depth_m=DEFAULT_GROOVE_DEPTH_M,
        calibration_factor=DEFAULT_CALIBRATION_FACTOR,
    )

    assert layout.segments[0].start_chainage_m == pytest.approx(0.0, abs=1e-9)


def test_last_segment_ends_at_total_length() -> None:
    """Test that the last segment ends at total_length_m."""
    melody = read_melody_csv(Path("examples/reference_melody.csv"))

    layout = compile_layout(
        melody=melody,
        speed_m_s=REFERENCE_SPEED_M_S,
        groove_width_m=DEFAULT_GROOVE_WIDTH_M,
        depth_m=DEFAULT_GROOVE_DEPTH_M,
        calibration_factor=DEFAULT_CALIBRATION_FACTOR,
    )

    assert layout.segments[-1].end_chainage_m == pytest.approx(
        layout.total_length_m, rel=1e-9, abs=1e-9
    )


def test_compile_layout_rejects_non_positive_speed() -> None:
    """Test that compile_layout rejects non-positive speed."""
    melody = read_melody_csv(Path("examples/reference_melody.csv"))

    with pytest.raises(UnitMismatchError, match="speed_m_s"):
        compile_layout(
            melody=melody,
            speed_m_s=0.0,
            groove_width_m=DEFAULT_GROOVE_WIDTH_M,
            depth_m=DEFAULT_GROOVE_DEPTH_M,
            calibration_factor=DEFAULT_CALIBRATION_FACTOR,
        )

    with pytest.raises(UnitMismatchError, match="speed_m_s"):
        compile_layout(
            melody=melody,
            speed_m_s=-1.0,
            groove_width_m=DEFAULT_GROOVE_WIDTH_M,
            depth_m=DEFAULT_GROOVE_DEPTH_M,
            calibration_factor=DEFAULT_CALIBRATION_FACTOR,
        )


def test_compile_layout_rejects_non_positive_width() -> None:
    """Test that compile_layout rejects non-positive groove width."""
    melody = read_melody_csv(Path("examples/reference_melody.csv"))

    with pytest.raises(UnitMismatchError, match="groove_width_m"):
        compile_layout(
            melody=melody,
            speed_m_s=REFERENCE_SPEED_M_S,
            groove_width_m=0.0,
            depth_m=DEFAULT_GROOVE_DEPTH_M,
            calibration_factor=DEFAULT_CALIBRATION_FACTOR,
        )


def test_compile_layout_rejects_non_positive_depth() -> None:
    """Test that compile_layout rejects non-positive depth."""
    melody = read_melody_csv(Path("examples/reference_melody.csv"))

    with pytest.raises(UnitMismatchError, match="depth_m"):
        compile_layout(
            melody=melody,
            speed_m_s=REFERENCE_SPEED_M_S,
            groove_width_m=DEFAULT_GROOVE_WIDTH_M,
            depth_m=0.0,
            calibration_factor=DEFAULT_CALIBRATION_FACTOR,
        )


def test_compile_layout_rejects_non_finite_inputs() -> None:
    """Test that compile_layout rejects non-finite inputs."""
    melody = read_melody_csv(Path("examples/reference_melody.csv"))

    for bad_val in [float("nan"), float("inf"), float("-inf")]:
        with pytest.raises(UnitMismatchError):
            compile_layout(
                melody=melody,
                speed_m_s=bad_val,
                groove_width_m=DEFAULT_GROOVE_WIDTH_M,
                depth_m=DEFAULT_GROOVE_DEPTH_M,
                calibration_factor=DEFAULT_CALIBRATION_FACTOR,
            )
        with pytest.raises(UnitMismatchError):
            compile_layout(
                melody=melody,
                speed_m_s=REFERENCE_SPEED_M_S,
                groove_width_m=bad_val,
                depth_m=DEFAULT_GROOVE_DEPTH_M,
                calibration_factor=DEFAULT_CALIBRATION_FACTOR,
            )
        with pytest.raises(UnitMismatchError):
            compile_layout(
                melody=melody,
                speed_m_s=REFERENCE_SPEED_M_S,
                groove_width_m=DEFAULT_GROOVE_WIDTH_M,
                depth_m=bad_val,
                calibration_factor=DEFAULT_CALIBRATION_FACTOR,
            )
