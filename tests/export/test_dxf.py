"""Tests for the DXF export adapter (export/dxf.py)."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime

import ezdxf
import pytest

from audio_musical_road.errors import MusicalRoadError
from audio_musical_road.export.dxf import write_dxf
from audio_musical_road.project.schema import ProjectFile
from audio_musical_road.safety import get_safety_banner


@pytest.fixture
def reference_project():
    """Load the reference project."""
    with open("examples/reference_project/project.json", encoding="utf-8") as f:
        return json.load(f)


@pytest.fixture
def make_acknowledgment(reference_project):
    """Create a valid acknowledgment from the reference project."""
    from audio_musical_road.project.acknowledgment import ReviewerAcknowledgment

    project_hash = reference_project["project_hash"]
    return ReviewerAcknowledgment(
        reviewer_name="Test Reviewer",
        reviewer_role="civil engineer",
        acknowledged_utc=datetime.fromisoformat("2026-11-28T12:00:00+00:00"),
        acknowledged_project_hash=project_hash,
        acknowledged_banner=get_safety_banner(),
    )


class TestWriteDxfCreatesFile:
    """test_write_dxf_creates_file"""

    def test_basic_write(self, tmp_path, reference_project, make_acknowledgment):
        """Basic DXF write creates a valid DXF file."""
        dxf_path = tmp_path / "nested" / "layout.dxf"
        ack = make_acknowledgment
        project = ProjectFile.model_validate(reference_project)

        sha256 = write_dxf(
            project=project,
            layout=None,
            acknowledgment=ack,
            path=dxf_path,
        )
        assert dxf_path.exists()
        assert sha256 == hashlib.sha256(dxf_path.read_bytes()).hexdigest()
        # Verify we can read it back
        doc = ezdxf.readfile(str(dxf_path))
        assert doc is not None


class TestWriteDxfEveryEntityOnProposalLayer:
    """test_write_dxf_every_entity_on_proposal_layer"""

    def test_modelspace_entities_on_proposal_prefix(
        self, tmp_path, reference_project, make_acknowledgment
    ):
        """Every entity in modelspace has a layer starting with 'PROPOSAL'."""
        dxf_path = tmp_path / "layout.dxf"
        ack = make_acknowledgment
        project = ProjectFile.model_validate(reference_project)

        write_dxf(
            project=project,
            layout=None,
            acknowledgment=ack,
            path=dxf_path,
        )
        doc = ezdxf.readfile(str(dxf_path))
        bad = []
        for entity in doc.modelspace():
            if not entity.dxf.layer.startswith("PROPOSAL"):
                bad.append((entity.dxftype(), entity.dxf.layer))
        assert not bad, f"Entities not on PROPOSAL layer: {bad}"

    @pytest.mark.parametrize("entity_location", ["modelspace", "block"])
    def test_invalid_layer_removes_existing_output(
        self,
        tmp_path,
        reference_project,
        make_acknowledgment,
        monkeypatch,
        entity_location,
    ):
        dxf_path = tmp_path / "layout.dxf"
        dxf_path.write_bytes(b"existing output")
        original_new = ezdxf.new

        def create_document_with_invalid_layer(dxfversion):
            doc = original_new(dxfversion)
            if entity_location == "modelspace":
                doc.modelspace().add_line((0, 0), (1, 0), dxfattribs={"layer": "0"})
            else:
                doc.blocks.new("UNSAFE_BLOCK").add_line((0, 0), (1, 0), dxfattribs={"layer": "0"})
            return doc

        monkeypatch.setattr(
            "audio_musical_road.export.dxf.new_dxf_document",
            create_document_with_invalid_layer,
        )

        with pytest.raises(MusicalRoadError, match="DXF post-condition violation"):
            write_dxf(
                project=ProjectFile.model_validate(reference_project),
                layout=None,
                acknowledgment=make_acknowledgment,
                path=dxf_path,
            )

        assert not dxf_path.exists()


class TestWriteDxfContainsNoForbiddenEntities:
    """test_write_dxf_contains_no_forbidden_entities"""

    def test_no_forbidden_entity_types(self, tmp_path, reference_project, make_acknowledgment):
        """No DIMENSION, INSERT, or ATTRIB entities exist."""
        dxf_path = tmp_path / "layout.dxf"
        ack = make_acknowledgment
        project = ProjectFile.model_validate(reference_project)

        write_dxf(
            project=project,
            layout=None,
            acknowledgment=ack,
            path=dxf_path,
        )
        doc = ezdxf.readfile(str(dxf_path))
        bad = []
        for entity in doc.modelspace():
            if entity.dxftype() in ("DIMENSION", "INSERT", "ATTRIB"):
                bad.append((entity.dxftype(), entity.dxf.layer))
        assert not bad, f"Forbidden entity types found: {bad}"

    def test_mtext_with_different_text_removes_existing_output(
        self, tmp_path, reference_project, make_acknowledgment, monkeypatch
    ):
        dxf_path = tmp_path / "layout.dxf"
        dxf_path.write_bytes(b"existing output")
        original_new = ezdxf.new

        def create_document_with_invalid_mtext(dxfversion):
            doc = original_new(dxfversion)
            doc.modelspace().add_mtext("not the safety banner", dxfattribs={"layer": "PROPOSAL"})
            return doc

        monkeypatch.setattr(
            "audio_musical_road.export.dxf.new_dxf_document",
            create_document_with_invalid_mtext,
        )

        with pytest.raises(MusicalRoadError, match="DXF post-condition violation"):
            write_dxf(
                project=ProjectFile.model_validate(reference_project),
                layout=None,
                acknowledgment=make_acknowledgment,
                path=dxf_path,
            )

        assert not dxf_path.exists()


class TestWriteDxfIsDeterministic:
    """test_write_dxf_is_deterministic"""

    def test_two_runs_same_project_byte_identical(
        self, tmp_path, reference_project, make_acknowledgment
    ):
        """Two runs with same project produce byte-identical DXF output."""
        dxf_path_1 = tmp_path / "layout1.dxf"
        dxf_path_2 = tmp_path / "layout2.dxf"
        ack = make_acknowledgment
        project = ProjectFile.model_validate(reference_project)

        write_dxf(
            project=project,
            layout=None,
            acknowledgment=ack,
            path=dxf_path_1,
        )
        write_dxf(
            project=project,
            layout=None,
            acknowledgment=ack,
            path=dxf_path_2,
        )

        # Compare file contents
        content_1 = dxf_path_1.read_bytes()
        content_2 = dxf_path_2.read_bytes()
        assert content_1 == content_2, "DXF output not deterministic across runs"
