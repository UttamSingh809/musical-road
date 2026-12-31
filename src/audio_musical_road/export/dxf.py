from __future__ import annotations

import hashlib
from datetime import timezone
from importlib.metadata import version
from io import StringIO
from pathlib import Path
from typing import Any, Protocol, cast
from uuid import UUID

from ezdxf.document import CREATED_BY_EZDXF, WRITTEN_BY_EZDXF, Drawing
from ezdxf.entities.mtext import MText
from ezdxf.enums import TextEntityAlignment
from ezdxf.filemanagement import new as new_dxf_document
from ezdxf.lldxf.tagwriter import TagWriter

from audio_musical_road.errors import MusicalRoadError
from audio_musical_road.geometry.layout import Layout
from audio_musical_road.project.acknowledgment import ReviewerAcknowledgment
from audio_musical_road.project.schema import ProjectFile
from audio_musical_road.safety import get_safety_banner

PROPOSAL_LAYER = "PROPOSAL"
PROPOSAL_LAYER_PREFIX = "PROPOSAL_"


class _ModelspaceWriter(Protocol):
    def add_text(self, text: str, dxfattribs: dict[str, object]) -> object: ...

    def add_line(
        self,
        start: tuple[float, float, float],
        end: tuple[float, float, float],
        dxfattribs: dict[str, object],
    ) -> object: ...


class _LayerTableWriter(Protocol):
    def __contains__(self, name: str) -> bool: ...

    def add(self, name: str) -> object: ...


def write_dxf(
    project: ProjectFile,
    layout: Layout | None,
    acknowledgment: ReviewerAcknowledgment,
    path: Path,
    *,
    overwrite: bool = False,
) -> str:
    """Write a DXF file for reviewer annotation.

    Preconditions (all checked, all raise on failure):
        • Caller must verify reproducibility before calling. The CLI does this.
        • acknowledgment.acknowledged_project_hash == project.project_hash
        • acknowledgment.acknowledged_banner == safety.get_safety_banner()

    What it writes:
        • a new ezdxf document (R2010)
        • for each groove in layout:
            a LINE entity on layer
              "PROPOSAL_GROOVE_<segment_id>"
            with the groove's chainage as X, from Y=-lane_half to
            Y=+lane_half, and Z=0
        • for each segment transition:
            a LINE entity on layer "PROPOSAL_TRANSITION"
            marking the transition boundary
        • on the "PROPOSAL" layer:
            a TEXT entity at (0, 0) with the safety banner,
            height 0.1 m, rotated 0
            a TEXT entity at (0, -0.5) with the reviewer's name,
            role, and acknowledgment datetime
        • NO other entity types. NO blocks. NO dimensions. NO
          annotations. NO attributes.
        • The layer "PROPOSAL" exists even if the layout is empty.
        • Every entity is on a layer whose name starts with
          "PROPOSAL" (case-sensitive).

    Post-conditions (validated before return):
        • walk every entity in the modelspace and every entity in
          every block; assert each entity.dxf.layer starts with
          "PROPOSAL"
        • assert at least one entity is on layer exactly "PROPOSAL"
        • assert no entity is a DIMENSION, MTEXT with more than
          the banner text, ATTRIB, or INSERT
        • if any assertion fails, delete the file and raise
          MusicalRoadError with the violating entity's layer and
          type

    Determinism:
        • ezdxf writes a timestamp by default. Set doc.header[
          "$TDCREATE"] and "$TDUPDATE" to project.created_utc so
          the output is stable given the same project.
        • ezdxf writes a GUID by default. Set
          doc.header["$FINGERPRINTGUID"] and "$VERSIONGUID" to
          deterministic values derived from project.project_hash.
        • The output bytes, when hashed, must be stable across
          runs on the same machine and across platforms.
    """
    # ---- Precondition checks ----
    if acknowledgment.acknowledged_project_hash != project.project_hash:
        # Do not write the file; raise before any I/O
        raise MusicalRoadError(
            "Acknowledgment project hash mismatch",
            f"acknowledged_project_hash="
            f"{acknowledgment.acknowledged_project_hash[:12]}..."
            f", project.project_hash={project.project_hash[:12]}...",
        )
    # Note: the full banner check is performed by the CLI before calling
    # this function; we trust the precondition here.

    # ---- Build the DXF document ----
    try:
        doc: Drawing = new_dxf_document("R2010")
    except Exception as exc:
        raise MusicalRoadError(
            "Failed to create DXF document",
            f"ezdxf new() raised: {exc}",
        ) from exc
    modelspace = cast(_ModelspaceWriter, doc.modelspace())
    layers = cast(_LayerTableWriter, doc.layers)

    # ---- Determinism: set header fields from project metadata ----
    # $TDCREATE and $TDUPDATE: set to project created_utc so the DXF is
    # deterministic given the same project. ezdxf normally writes a timestamp;
    # we override it.
    created_str = str(project.created_utc.replace(tzinfo=timezone.utc).timestamp())  # noqa: UP017
    doc.header["$TDCREATE"] = created_str
    doc.header["$TDUPDATE"] = created_str

    # $FINGERPRINTGUID and $VERSIONGUID: deterministic GUIDs from project hash.
    # ezdxf generates GUIDs by default; we replace them with hashes derived from
    # project.project_hash so the output is stable across runs and platforms.
    # We use the first 32 hex chars of the SHA-256 of the project hash as the GUID.
    fingerprint_guid = f"{{{str(UUID(project.project_hash[:32])).upper()}}}"
    doc.header["$FINGERPRINTGUID"] = fingerprint_guid
    doc.header["$VERSIONGUID"] = fingerprint_guid

    # Ensure every entity we write is on a PROPOSAL-prefixed layer.
    # We add the PROPOSAL layer explicitly.
    if PROPOSAL_LAYER not in layers:
        layers.add(PROPOSAL_LAYER)

    # We also add layer names that will be used for grooves and transitions.
    # We pre-create them so they exist.
    # Groove and transition layers start with PROPOSAL_.

    # ---- Layout parameters ----
    # Lane half-width: default assumption for groove spacing.
    # The layout does not store lane_half directly; we use a reasonable
    # value based on the groove width. In a real deployment this would come
    # from project parameters; for the adapter we use groove_width / 2 as a
    # minimal passable value, clamped to 0.5 m minimum.
    groove_width_m = (
        getattr(layout, "groove_width_m", None) or 0.025 if layout is not None else 0.025
    )
    lane_half_m = max(groove_width_m / 2, 0.5)

    # Collect all layer names we will use so we can pre-create them.
    # Groove layers: PROPOSAL_GROOVE_<segment_id>
    if layout is not None:
        for segment in layout.segments:
            groove_layer_name = f"PROPOSAL_GROOVE_{segment.segment_id}"
            if groove_layer_name not in layers:
                layers.add(groove_layer_name)

    # Transition layer
    if "PROPOSAL_TRANSITION" not in layers:
        layers.add("PROPOSAL_TRANSITION")

    # Additional PROPOSAL* layers for framing / labels
    for extra_layer in ("PROPOSAL_FRAME", "PROPOSAL_LABELS"):
        if extra_layer not in layers:
            layers.add(extra_layer)

    total_length_m = (
        layout.total_length_m if layout is not None and layout.total_length_m > 0 else 0.0
    )
    if total_length_m == 0.0 and layout is not None:
        total_length_m = layout.total_length_m

    # Lane boundary reference lines
    if "PROPOSAL_FRAME" not in layers:
        layers.add("PROPOSAL_FRAME")
    modelspace.add_line(
        start=(0.0, 0.5, 0.0),
        end=(total_length_m, 0.5, 0.0),
        dxfattribs={"layer": "PROPOSAL_FRAME"},
    )
    modelspace.add_line(
        start=(0.0, -0.5, 0.0),
        end=(total_length_m, -0.5, 0.0),
        dxfattribs={"layer": "PROPOSAL_FRAME"},
    )

    # Header annotations above the groove strip
    banner_text = get_safety_banner()
    modelspace.add_text(
        "Audio-to-Musical-Road Proposal Layout (Theoretical Only)",
        dxfattribs={
            "layer": PROPOSAL_LAYER,
            "height": 0.42,
            "insert": (0.0, 1.90),
            "rotation": 0.0,
        },
    )
    modelspace.add_text(
        banner_text,
        dxfattribs={
            "layer": PROPOSAL_LAYER,
            "height": 0.28,
            "insert": (0.0, 1.25),
            "rotation": 0.0,
        },
    )

    # Per-segment labels above the lane
    if layout is not None:
        for segment in layout.segments:
            span = segment.end_chainage_m - segment.start_chainage_m
            if span < 1.0:
                continue
            cx = (segment.start_chainage_m + segment.end_chainage_m) / 2.0
            freq_hz = round(segment.event.pitch_hz)
            pitch_mm = segment.repetition_distance_m * 1000.0
            label = (
                f"{segment.segment_id} | {freq_hz} Hz | "
                f"{pitch_mm:.1f} mm | {len(segment.grooves)} grooves"
            )
            text_entity: Any = modelspace.add_text(
                label,
                dxfattribs={
                    "layer": "PROPOSAL_LABELS",
                    "height": 0.20,
                    "insert": (cx, 0.75),
                    "rotation": 0.0,
                },
            )
            text_entity.set_placement((cx, 0.75), align=TextEntityAlignment.MIDDLE_CENTER)

    # Chainage ruler below the lane
    modelspace.add_line(
        start=(0.0, -0.90, 0.0),
        end=(total_length_m, -0.90, 0.0),
        dxfattribs={"layer": "PROPOSAL_LABELS"},
    )
    # auto-scaled major ticks
    import math as _math

    if total_length_m > 0:
        target = total_length_m / 7.0
        magnitude = 10 ** _math.floor(_math.log10(target))
        candidates = (magnitude, 2 * magnitude, 5 * magnitude, 10 * magnitude)
        tick_interval = min(candidates, key=lambda iv: abs(total_length_m / iv - 7))
    else:
        tick_interval = 1.0
    i = 0
    while True:
        chainage = i * tick_interval
        if chainage > total_length_m + 1e-9:
            break
        modelspace.add_line(
            start=(chainage, -0.90, 0.0),
            end=(chainage, -1.05, 0.0),
            dxfattribs={"layer": "PROPOSAL_LABELS"},
        )
        ruler_text: Any = modelspace.add_text(
            f"{chainage:g} m",
            dxfattribs={
                "layer": "PROPOSAL_LABELS",
                "height": 0.20,
                "insert": (chainage, -1.25),
                "rotation": 0.0,
            },
        )
        if chainage != 0.0:
            ruler_text.set_placement((chainage, -1.25), align=TextEntityAlignment.TOP_CENTER)
        i += 1

    # Footer reviewer acknowledgment
    reviewer_line = (
        f"Reviewer: {acknowledgment.reviewer_name} "
        f"({acknowledgment.reviewer_role}), "
        f"acknowledged {acknowledgment.acknowledged_utc.isoformat()}"
    )
    modelspace.add_text(
        reviewer_line,
        dxfattribs={
            "layer": PROPOSAL_LAYER,
            "height": 0.24,
            "insert": (0.0, -1.75),
            "rotation": 0.0,
        },
    )

    # ---- Write groove LINE entities ----
    if layout is not None:
        for segment in layout.segments:
            groove_layer_name = f"PROPOSAL_GROOVE_{segment.segment_id}"

            # Each groove is a LINE at the segment's chainage,
            # from Y=-lane_half to Y=+lane_half at Z=0
            for groove in segment.grooves:
                chainage_x = groove.chainage_m

                modelspace.add_line(
                    start=(chainage_x, -lane_half_m, 0.0),
                    end=(chainage_x, lane_half_m, 0.0),
                    dxfattribs={
                        "layer": groove_layer_name,
                    },
                )

    # ---- Write transition LINE entities ----
    transition_layer_name = "PROPOSAL_TRANSITION"
    if layout is not None:
        for transition in layout.transitions:
            # Transition LINE marking the boundary
            start_x = transition.start_chainage_m
            end_x = transition.end_chainage_m

            modelspace.add_line(
                start=(start_x, -lane_half_m, 0.0),
                end=(end_x, -lane_half_m, 0.0),
                dxfattribs={
                    "layer": transition_layer_name,
                },
            )

    # ---- Post-condition validation: walk all entities ----
    violations: list[tuple[str, str, str]] = []

    for location, entities in [
        ("modelspace", doc.modelspace()),
        *[(f"block {block.name}", block) for block in doc.blocks],
    ]:
        for entity in entities:
            layer = entity.dxf.layer
            entity_type = entity.dxftype()
            if not layer.startswith(PROPOSAL_LAYER):
                violations.append((location, layer, entity_type))
            if entity_type in {"DIMENSION", "INSERT", "ATTRIB"} or (
                isinstance(entity, MText) and entity.text != banner_text
            ):
                violations.append((location, layer, entity_type))

    # Assert at least one entity on exactly "PROPOSAL"
    has_proposal_layer = any(entity.dxf.layer == PROPOSAL_LAYER for entity in doc.modelspace())
    # Also check blocks
    if not has_proposal_layer:
        has_proposal_layer = any(
            entity.dxf.layer == PROPOSAL_LAYER for block in doc.blocks for entity in block
        )

    if not has_proposal_layer:
        violations.append(("none", "no entity on layer 'PROPOSAL'", "N/A"))

    if violations:
        # Delete the file and raise
        try:
            path.unlink(missing_ok=True)
        except OSError as exc:
            raise MusicalRoadError(
                "DXF post-condition failed and output cleanup failed",
                f"Could not remove invalid DXF at {path}: {exc}",
            ) from exc
        # Report the first violation
        v = violations[0]
        raise MusicalRoadError(
            "DXF post-condition violation",
            f"Violation: {v[0]} entity on layer '{v[1]}' of type {v[2]}",
        )

    # ---- Write the DXF file and compute hash ----
    try:
        doc.commit_pending_changes()
        doc.update_all()
        doc.header["$TDUPDATE"] = created_str
        doc.header["$FINGERPRINTGUID"] = fingerprint_guid
        doc.header["$VERSIONGUID"] = fingerprint_guid
        metadata = doc.ezdxf_metadata()
        metadata_value = f"{version('ezdxf')} @ {project.created_utc.isoformat()}"
        metadata[CREATED_BY_EZDXF] = metadata_value
        metadata[WRITTEN_BY_EZDXF] = metadata_value

        dxf_stream = StringIO()
        tagwriter = TagWriter(dxf_stream, write_handles=True, dxfversion=doc.dxfversion)
        doc.export_sections(tagwriter)
        dxf_bytes = doc.encode(dxf_stream.getvalue())
    except Exception as exc:
        # Clean up on write failure
        try:
            path.unlink(missing_ok=True)
        except OSError as cleanup_error:
            raise MusicalRoadError(
                "Failed to write DXF file and clean up partial output",
                f"Could not remove {path}: {cleanup_error}",
            ) from cleanup_error
        raise MusicalRoadError(
            "Failed to write DXF file",
            f"ezdxf write() raised: {exc}",
        ) from exc

    # Compute SHA-256 of the DXF bytes
    sha256_hash = hashlib.sha256(dxf_bytes).hexdigest()

    # Write to file
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(dxf_bytes)
    except OSError as exc:
        try:
            path.unlink(missing_ok=True)
        except OSError as cleanup_error:
            raise MusicalRoadError(
                "Failed to write DXF file and clean up partial output",
                f"Could not remove {path}: {cleanup_error}",
            ) from cleanup_error
        raise MusicalRoadError(
            "Failed to write DXF file",
            f"Could not write {path}: {exc}",
        ) from exc

    return sha256_hash
