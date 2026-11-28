"""Minimal tests for the acknowledgment module."""

from __future__ import annotations

from audio_musical_road.project.schema import ProjectFile


def test_basic_import():
    """Test that the basic project schema imports correctly."""
    project = ProjectFile(
        schema_version="1.0",
        created_utc="2026-11-28T12:00:00Z",
        software_version="1.1.0",
        project_hash="a" * 64,
        source={"kind": "manual", "source_path": "melody.csv", "source_hash": "b" * 64, "melody_hash": "c" * 64},
        design_parameters={"target_speed_m_s": 13.88888888888889, "groove_width_m": 0.025, "groove_depth_m": 0.004, "road_length_budget_m": None, "min_repetition_distance_m": 0.03, "speed_min_m_s": 11.11111111111111, "speed_max_m_s": 16.666666666666668, "depth_min_m": 0.003, "depth_max_m": 0.005, "width_min_m": 0.02, "min_note_duration_s": 0.1, "tight_tolerance_margin_m": 0.002, "large_interval_semitones": 12},
        calibration={"factor": 1.0, "source": "default", "notes": None},
        constraints={"hard_failures": 0, "warnings": (), "checker_version": "1.0"},
        transformations={"applied": False, "entry_count": 0, "entries_hash": "d" * 64},
        geometry_path="chainage.csv",
        geometry_hash="e" * 64,
        safety_notice="Theoretical proposal \u2014 not a construction specification. Requires professional civil, traffic, acoustics, and safety engineering review, authority approval, and controlled validation.",
    )
    assert project is not None