"""Conftest for CLI and export tests."""

from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path

import pytest

from audio_musical_road.safety import get_safety_banner


@pytest.fixture
def reference_project_json() -> Path:
    """Path to the reference project JSON file."""
    return Path("examples/reference_project/project.json")


@pytest.fixture
def missing_project_json() -> Path:
    """Path to a non-existent project file."""
    return Path("/tmp/nonexistent_project.json")


@pytest.fixture
def valid_acknowledgment_path(tmp_path: Path, reference_project_json: Path) -> Path:
    """Path to a valid acknowledgment JSON file for the reference project."""
    # Read the project hash and safety banner from the reference project
    project_data = json.loads(reference_project_json.read_text(encoding="utf-8"))
    project_hash = project_data["project_hash"]
    safety_banner = get_safety_banner()

    # Create a valid acknowledgment
    from audio_musical_road.project.acknowledgment import ReviewerAcknowledgment

    ack = ReviewerAcknowledgment(
        reviewer_name="Test Reviewer",
        reviewer_role="civil engineer",
        acknowledged_utc="2026-11-28T12:00:00+00:00",
        acknowledged_project_hash=project_hash,
        acknowledged_banner=safety_banner,
    )

    ack_path = tmp_path / "valid_acknowledgment.json"
    ack_path.write_text(json.dumps(asdict(ack), indent=2))
    return ack_path
