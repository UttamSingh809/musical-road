"""Minimal tests for the acknowledgment module."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

import pytest

from audio_musical_road.errors import ConfirmationRequiredError
from audio_musical_road.project.acknowledgment import (
    ReviewerAcknowledgment,
    read_acknowledgment,
    verify_acknowledgment,
)
from audio_musical_road.project.schema import ProjectFile
from audio_musical_road.safety import get_safety_banner


def test_read_acknowledgment_rejects_non_object_json(tmp_path: Path) -> None:
    acknowledgment_path = tmp_path / "acknowledgment.json"
    acknowledgment_path.write_text("[]", encoding="utf-8")

    with pytest.raises(ConfirmationRequiredError, match="not valid JSON"):
        read_acknowledgment(acknowledgment_path)


def test_verify_acknowledgment_helper_checks_project_hash() -> None:
    project = ProjectFile.model_validate_json(
        Path("examples/reference_project/project.json").read_text(encoding="utf-8")
    )
    acknowledgment = ReviewerAcknowledgment(
        reviewer_name="Test Reviewer",
        reviewer_role="civil engineer",
        acknowledged_utc=datetime.fromisoformat("2026-11-28T12:00:00+00:00"),
        acknowledged_project_hash="0" * 64,
        acknowledged_banner=project.safety_notice,
    )

    with pytest.raises(ConfirmationRequiredError, match="Project hash mismatch"):
        verify_acknowledgment(acknowledgment, project)


def test_basic_import():
    """Test that the basic project schema imports correctly."""
    project = ProjectFile(
        schema_version="1.0",
        created_utc="2026-11-28T12:00:00Z",
        software_version="1.1.0",
        project_hash="a" * 64,
        source={
            "kind": "manual",
            "source_path": "melody.csv",
            "source_hash": "b" * 64,
            "melody_hash": "c" * 64,
        },
        design_parameters={
            "target_speed_m_s": 13.88888888888889,
            "groove_width_m": 0.025,
            "groove_depth_m": 0.004,
            "road_length_budget_m": None,
            "min_repetition_distance_m": 0.03,
            "speed_min_m_s": 11.11111111111111,
            "speed_max_m_s": 16.666666666666668,
            "depth_min_m": 0.003,
            "depth_max_m": 0.005,
            "width_min_m": 0.02,
            "min_note_duration_s": 0.1,
            "tight_tolerance_margin_m": 0.002,
            "large_interval_semitones": 12,
        },
        calibration={"factor": 1.0, "source": "default", "notes": None},
        constraints={"hard_failures": 0, "warnings": (), "checker_version": "1.0"},
        transformations={"applied": False, "entry_count": 0, "entries_hash": "d" * 64},
        geometry_path="chainage.csv",
        geometry_hash="e" * 64,
        safety_notice=get_safety_banner(),
    )
    assert project is not None
