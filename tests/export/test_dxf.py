"""Tests for the DXF export adapter (export/dxf.py)."""

from __future__ import annotations

import json
import pytest

from audio_musical_road.errors import MusicalRoadError
from audio_musical_road.geometry.layout import Layout, Segment, Transition
from audio_musical_road.melody.schemas import MusicalEvent
from audio_musical_road.project.hashing import sha256_of_json
from audio_musical_road.project.schema import ProjectFile
from audio_musical_road.project.acknowledgment import ReviewerAcknowledgment


def make_acknowledgment():
    """Create a valid acknowledgment for testing."""
    return ReviewerAcknowledgment(
        reviewer_name="Test Reviewer",
        reviewer_role="civil engineer",
        acknowledged_utc="2026-11-28T12:00:00+00:00",
        acknowledged_project_hash="a" * 64,
        acknowledged_banner="Theoretical proposal \u2014 not a construction specification. Requires professional civil, traffic, acoustics, and safety engineering review, authority approval, and controlled validation.",
    )


class TestWriteDxfCreatesFile:
    """test_write_dxf_creates_file"""

    def test_basic_write(self, tmp_path, make_acknowledgment):
        """Basic DXF write creates a valid DXF file."""
        dxf_path = tmp_path / "layout.dxf"
        ack = make_acknowledgment()
        from audio_musical_road.export.dxf import write_dxf
        sha256 = write_dxf(
            project=None,  # will be filled by other tests
            layout=None,
            acknowledgment=ack,
            path=dxf_path,
        )
        assert dxf_path.exists()
        # Verify we can read it back
        import ezdxf
        doc = ezdxf.readfile(str(dxf_path))
        assert doc is not None


class TestWriteDxfEveryEntityOnProposalLayer:
    """test_write_dxf_every_entity_on_proposal_layer"""

    def test_modelspace_entities_on_proposal_prefix(
        self, tmp_path, make_acknowledgment
    ):
        """Every entity in modelspace has a layer starting with 'PROPOSAL_'."""
        dxf_path = tmp_path / "layout.dxf"
        ack = make_acknowledgment()
        from audio_musical_road.export.dxf import write_dxf
        write_dxf(
            project=None,
            layout=None,
            acknowledgment=ack,
            path=dxf_path,
        )
        import ezdxf
        doc = ezdxf.readfile(str(dxf_path))
        bad = []
        for entity in doc.modelspace():
            if not entity.dxf.layer.startswith("PROPOSAL_"):
                bad.append((entity.dxftype(), entity.dxf.layer))
        assert not bad, f"Entities not on PROPOSAL_ layer: {bad}"


class TestWriteDxfContainsNoForbiddenEntities:
    """test_write_dxf_contains_no_forbidden_entities"""

    def test_no_forbidden_entity_types(
        self, tmp_path, make_acknowledgment
    ):
        """No DIMENSION, INSERT, or ATTRIB entities exist."""
        dxf_path = tmp_path / "layout.dxf"
        ack = make_acknowledgment()
        from audio_musical_road.export.dxf import write_dxf
        write_dxf(
            project=None,
            layout=None,
            acknowledgment=ack,
            path=dxf_path,
        )
        import ezdxf
        doc = ezdxf.readfile(str(dxf_path))
        bad = []
        for entity in doc.modelspace():
            if entity.dxftype() in ("DIMENSION", "INSERT", "ATTRIB"):
                bad.append((entity.dxftype(), entity.dxf.layer))
        assert not bad, f"Forbidden entity types found: {bad}"


class TestWriteDxfIsDeterministic:
    """test_write_dxf_is_deterministic"""

    def test_two_runs_same_project_byte_identical(
        self, tmp_path, make_acknowledgment
    ):
        """Two runs with same project produce byte-identical DXF output."""
        dxf_path_1 = tmp_path / "layout1.dxf"
        dxf_path_2 = tmp_path / "layout2.dxf"
        ack = make_acknowledgment()
        from audio_musical_road.export.dxf import write_dxf
        write_dxf(
            project=None,
            layout=None,
            acknowledgment=ack,
            path=dxf_path_1,
        )
        write_dxf(
            project=None,
            layout=None,
            acknowledgment=ack,
            path=dxf_path_2,
        )

        # Compare file contents
        content_1 = dxf_path_1.read_bytes()
        content_2 = dxf_path_2.read_bytes()
        assert content_1 == content_2, "DXF output not deterministic across runs"