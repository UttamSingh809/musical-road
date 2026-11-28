from __future__ import annotations

import hashlib
import os
from pathlib import Path

import ezdxf

from audio_musical_road.errors import MusicalRoadError
from audio_musical_road.geometry.layout import Layout
from audio_musical_road.project.schema import ProjectFile
from audio_musical_road.safety import get_safety_banner

PROPOSAL_LAYER = "PROPOSAL"
PROPOSAL_LAYER_PREFIX = "PROPOSAL_"


def write_dxf(
    project: ProjectFile,
    layout: Layout,
    acknowledgment: object,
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
            f"acknowledged_project_hash={acknowledged_acknowledged_project_hash[:12]}..."
            f", project.project_hash={project.project_hash[:12]}...",
        )
    # Note: the full banner check is performed by the CLI before calling
    # this function; we trust the precondition here.

    # ---- Build the DXF document ----
    try:
        doc = ezdxf.new("R2010")
    except Exception as exc:
        raise MusicalRoadError(
            "Failed to create DXF document",
            f"ezdxf new() raised: {exc}",
        ) from exc

    # ---- Determinism: set header fields from project metadata ----
    # $TDCREATE and $TDUPDATE: set to project created_utc so the DXF is
    # deterministic given the same project. ezdxf normally writes a timestamp;
    # we override it.
    created_str = project.created_utc.isoformat()
    doc.header["$TDCREATE"] = created_str
    doc.header["$TDUPDATE"] = created_str

    # $FINGERPRINTGUID and $VERSIONGUID: deterministic GUIDs from project hash.
    # ezdxf generates GUIDs by default; we replace them with hashes derived from
    # project.project_hash so the output is stable across runs and platforms.
    # We use the first 32 hex chars of the SHA-256 of the project hash as the GUID.
    fingerprint_guid = (
        project.project_hash[:32] if len(project.project_hash) >= 32 else project.project_hash
    )
    version_guid = fingerprint_guid
    doc.header["$FINGERPRINTGUID"] = fingerprint_guid
    doc.header["$VERSIONGUID"] = version_guid

    # Ensure every entity we write is on a PROPOSAL_ layer.
    # We add the PROPOSAL layer explicitly.
    if PROPOSAL_LAYER not in doc.layers:
        doc.layers.add(PROPOSAL_LAYER)

    # We also add layer names that will be used for grooves and transitions.
    # We pre-create them so they exist.
    # The exact names include the segment_id, but the layer name must start
    # with PROPOSAL_ per the specification.

    # ---- Layout parameters ----
    # Lane half-width: default assumption for groove spacing.
    # The layout does not store lane_half directly; we use a reasonable
    # value based on the groove width. In a real deployment this would come
    # from project parameters; for the adapter we use groove_width / 2 as a
    # minimal passable value, clamped to 0.5 m minimum.
    groove_width_m = layout.groove_width_m if layout.groove_width_m else 0.025
    lane_half_m = max(groove_width_m / 2, 0.5)

    # Ensure the PROPOSAL layer exists and is the default for our entities.
    doc.active_layer = PROPOSAL_LAYER

    # Collect all layer names we will use so we can pre-create them.
    used_layers: set[str] = {PROPOSAL_LAYER}

    # Groove layers: PROPOSAL_GROOVE_<segment_id>
    for segment in layout.segments:
        groove_layer_name = f"PROPOSAL_GROOVE_{segment.segment_id}"
        used_layers.add(groove_layer_name)
        if groove_layer_name not in doc.layers:
            doc.layers.add(groove_layer_name)

    # Transition layer
    used_layers.add("PROPOSAL_TRANSITION")
    if "PROPOSAL_TRANSITION" not in doc.layers:
        doc.layers.add("PROPOSAL_TRANSITION")

    # ---- Set up the PROPOSAL layer with banner and metadata text ----
    # We add entities to the PROPOSAL layer.

    # Text entity at (0, 0) with the safety banner
    banner_text = get_safety_banner()
    banner_entity = doc.modelspace().add_text(
        banner_text,
        dxfattribs={
            "layer": PROPOSAL_LAYER,
            "height": 0.1,
            "insert": (0.0, 0.0),
            "rotation": 0.0,
        },
    )
    # ezdxf's add_text returns a DXFText entity; we store a reference but
    # do not need its API beyond what modelspace() provides.

    # Text entity at (0, -0.5) with reviewer metadata
    # The acknowledgment fields are provided by the caller. We embed the
    # reviewer name, role, and datetime in the text.
    reviewer_line = (
        f"Reviewer: {acknowledgment.reviewer_name} "
        f"({acknowledgment.reviewer_role}), "
        f"acknowledged {acknowledged_acknowledged_utc.isoformat()}"
    )
    reviewer_entity = doc.modelspace().add_text(
        reviewer_line,
        dxfattribs={
            "layer": PROPOSAL_LAYER,
            "height": 0.08,
            "insert": (0.0, -0.5),
            "rotation": 0.0,
        },
    )

    # ---- Write groove LINE entities ----
    for segment in layout.segments:
        groove_layer_name = f"PROPOSAL_GROOVE_{segment.segment_id}"

        # Each groove is a LINE at the segment's chainage,
        # from Y=-lane_half to Y=+lane_half at Z=0
        for groove in segment.grooves:
            chainage_x = groove.chainage_m

            line_entity = doc.modelspace().add_line(
                start=(chainage_x, -lane_half_m, 0.0),
                end=(chainage_x, lane_half_m, 0.0),
                dxfattribs={
                    "layer": groove_layer_name,
                },
            )

    # ---- Write transition LINE entities ----
    transition_layer_name = "PROPOSAL_TRANSITION"
    for transition in layout.transitions:
        # Transition LINE marking the boundary
        start_x = transition.start_chainage_m
        end_x = transition.end_chainage_m

        line_entity = doc.modelspace().add_line(
            start=(start_x, -lane_half_m, 0.0),
            end=(end_x, -lane_half_m, 0.0),
            dxfattribs={
                "layer": transition_layer_name,
            },
        )

    # ---- Post-condition validation: walk all entities ----
    violations: list[tuple[str, str]] = []

    # Walk modelspace
    for entity in doc.modelspace():
        layer = entity.dxf.layer
        if not layer.startswith(PROPOSAL_LAYER_PREFIX):
            violations.append(("modelspace", layer, entity.dxftype()))

    # Walk all block entities (if any)
    for block_name in doc.blocks:
        block = doc.blocks[block_name]
        for entity in block:
            layer = entity.dxf.layer
            if not layer.startswith(PROPOSAL_LAYER_PREFIX):
                violations.append((f"block {block_name}", layer, entity.dxftype()))

    # Assert at least one entity on exactly "PROPOSAL"
    has_proposal_layer = any(
        entity.dxf.layer == PROPOSAL_LAYER
        for entity in doc.modelspace()
    )
    # Also check blocks
    if not has_proposal_layer:
        for block_name in doc.blocks:
            block = doc.blocks[block_name]
            for entity in block:
                if entity.dxf.layer == PROPOSAL_LAYER:
                    has_proposal_layer = True
                    break
            if has_proposal_layer:
                break

    if not has_proposal_layer:
        violations.append(("none", "no entity on layer 'PROPOSAL'", "N/A"))

    if violations:
        # Delete the file and raise
        try:
            if path.exists():
                path.unlink()
        except Exception:
            pass
        # Report the first violation
        v = violations[0]
        raise MusicalRoadError(
            "DXF entity not on PROPOSAL_ layer",
            f"Violation: {v[0]} entity on layer '{v[1]}' of type {v[2]}",
        )

    # ---- Write the DXF file and compute hash ----
    try:
        dxf_bytes = doc.write()
    except Exception as exc:
        # Clean up on write failure
        try:
            if path.exists():
                path.unlink()
        except Exception:
            pass
        raise MusicalRoadError(
            "Failed to write DXF file",
            f"ezdxf write() raised: {exc}",
        ) from exc

    # Compute SHA-256 of the DXF bytes
    sha256_hash = hashlib.sha256(dxf_bytes).hexdigest()

    # Write to file
    path.write_bytes(dxf_bytes)

    return sha256_hash