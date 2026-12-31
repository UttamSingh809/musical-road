from __future__ import annotations

import hashlib
import xml.etree.ElementTree as ET
from pathlib import Path

import svgwrite

from audio_musical_road.geometry.layout import Layout
from audio_musical_road.project.schema import ProjectFile
from audio_musical_road.safety import get_safety_banner

"""SVG export for annotated road groove layouts.

This module renders a deterministic SVG layout with the mandatory safety
banner. The SVG contains the banner twice: once in a visible header box,
once in an SVG <metadata> tag for automated scanners.
"""

# SVG constants
HEADER_HEIGHT_RATIO = 0.15  # Top 15% for header
FOOTER_HEIGHT_RATIO = 0.10  # Bottom 10% for footer
LANE_HEIGHT_MM = 40  # Lane band height in mm (SVG units)
CHAINAGE_TICK_INTERVAL_M = 5  # Chainage axis tick every 5 m
GROOVE_TICK_HEIGHT_MM = 3  # Groove tick mark height in mm
DEPTH_SCALE = 1.0  # Depth is 1 SVG unit = 1 mm


def _format_speed_kmh(speed_m_s: float) -> str:
    """Format speed in km/h."""
    return f"{speed_m_s * 3.6:.1f}"


def _format_mm(value_m: float) -> str:
    """Format meters as mm with 1 decimal."""
    return f"{value_m * 1000:.1f}"


def _format_date(iso_date: str) -> str:
    """Format ISO date for display."""
    # Just use the date part
    return iso_date.split("T")[0]


def render_svg(
    layout: Layout,
    project: ProjectFile,
    path: Path,
    *,
    overwrite: bool = False,
) -> str:
    """Render an annotated layout SVG and return its SHA-256 hex digest.

    The SVG structure:
    - viewBox in metres (1 SVG unit = 1 m); scaled to fit width
    - Header block (top 15%): title, safety banner in red box, metadata line
    - Layout strip: horizontal lane with groove ticks, segments, transitions
    - Footer block (bottom 10%): transformation log count, warnings, version

    The safety banner appears twice:
    1. In the header box (visible)
    2. In an SVG <metadata> tag (for automated scanners)

    Args:
        layout: The Layout to render.
        project: The ProjectFile for metadata.
        path: Output path.
        overwrite: If True, overwrite existing file. If False (default),
                   raise FileExistsError if file exists.

    Returns:
        SHA-256 hex digest of the exact SVG bytes written.

    Raises:
        FileExistsError: If path exists and overwrite=False.
    """
    if path.exists() and not overwrite:
        raise FileExistsError(f"File already exists: {path}")

    # Create parent directories
    path.parent.mkdir(parents=True, exist_ok=True)

    # Calculate layout dimensions
    total_length_m = layout.total_length_m
    if total_length_m <= 0:
        total_length_m = 1.0  # Fallback

    # SVG dimensions: width scales to content, height fixed for header+lane+footer
    # Use 1 SVG unit = 1 mm for the lane area, but chainage in metres
    # We'll scale chainage to fit a reasonable width
    canvas_width_mm = 1200  # 1.2 m canvas width in mm
    canvas_height_mm = 300  # 300 mm canvas height

    # Chainage scaling: 1 m = X mm on canvas
    chainage_scale = canvas_width_mm / total_length_m if total_length_m > 0 else 1.0

    # Y positions
    header_height = canvas_height_mm * HEADER_HEIGHT_RATIO
    footer_height = canvas_height_mm * FOOTER_HEIGHT_RATIO
    lane_y_start = header_height
    lane_y_center = lane_y_start + (canvas_height_mm - header_height - footer_height) / 2
    footer_y_start = canvas_height_mm - footer_height

    # Create SVG drawing
    dwg = svgwrite.Drawing(
        str(path),
        size=(f"{canvas_width_mm}mm", f"{canvas_height_mm}mm"),
        viewBox=f"0 0 {canvas_width_mm} {canvas_height_mm}",
        profile="full",
    )

    # Add metadata tag with safety banner (for automated scanners)
    metadata_elem = ET.Element("metadata")
    metadata_elem.text = get_safety_banner()
    dwg.set_metadata(metadata_elem)

    # ===== HEADER BLOCK =====
    # Background for header
    header_bg = dwg.rect(
        insert=(0, 0),
        size=(canvas_width_mm, header_height),
        fill="#f8f8f8",
        stroke="#cccccc",
        stroke_width=1,
    )
    dwg.add(header_bg)

    # Title
    title = dwg.text(
        "Audio-to-Musical-Road Layout Proposal",
        insert=(10, 20),
        font_size=14,
        font_weight="bold",
        font_family="Arial, sans-serif",
        fill="#333333",
    )
    dwg.add(title)

    # Safety banner in a red-bordered box
    banner_y = 35
    banner_box_height = header_height - banner_y - 5
    banner_box = dwg.rect(
        insert=(10, banner_y),
        size=(canvas_width_mm - 20, banner_box_height),
        fill="#fff0f0",
        stroke="#cc0000",
        stroke_width=2,
        rx=3,
        ry=3,
    )
    dwg.add(banner_box)

    banner_text = dwg.text(
        get_safety_banner(),
        insert=(15, banner_y + 15),
        font_size=10,
        font_family="monospace",
        fill="#cc0000",
    )
    # Wrap text if needed (svgwrite doesn't auto-wrap, so we manually split)
    # For now, use a single line; in production we'd use tspans
    dwg.add(banner_text)

    # Metadata line
    source_kind = project.source.kind
    speed_kmh = _format_speed_kmh(project.design_parameters.target_speed_m_s)
    width_mm = _format_mm(project.design_parameters.groove_width_m)
    depth_mm = _format_mm(project.design_parameters.groove_depth_m)
    created_date = _format_date(project.created_utc.isoformat())
    proj_hash_short = project.project_hash[:12]

    metadata_line = (
        f"Project {proj_hash_short} · created {created_date} · "
        f"source {source_kind} · speed {speed_kmh} km/h · "
        f"width {width_mm} mm · depth {depth_mm} mm"
    )
    meta_text = dwg.text(
        metadata_line,
        insert=(10, header_height - 5),
        font_size=9,
        font_family="Arial, sans-serif",
        fill="#666666",
    )
    dwg.add(meta_text)

    # ===== LAYOUT STRIP =====
    # Lane background
    lane_bg = dwg.rect(
        insert=(0, lane_y_start),
        size=(canvas_width_mm, canvas_height_mm - header_height - footer_height),
        fill="#ffffff",
        stroke="#dddddd",
        stroke_width=1,
    )
    dwg.add(lane_bg)

    # Chainage axis line
    axis_y = lane_y_center
    axis = dwg.line(
        start=(0, axis_y),
        end=(canvas_width_mm, axis_y),
        stroke="#999999",
        stroke_width=1,
        stroke_dasharray="5,5",
    )
    dwg.add(axis)

    # Chainage ticks every 5 m
    _ = CHAINAGE_TICK_INTERVAL_M * chainage_scale
    num_ticks = int(total_length_m / CHAINAGE_TICK_INTERVAL_M) + 1
    for i in range(num_ticks + 1):
        chainage_m = i * CHAINAGE_TICK_INTERVAL_M
        if chainage_m > total_length_m:
            break
        x = chainage_m * chainage_scale
        # Tick mark
        tick = dwg.line(
            start=(x, axis_y - 5),
            end=(x, axis_y + 5),
            stroke="#666666",
            stroke_width=1,
        )
        dwg.add(tick)
        # Label
        label = dwg.text(
            f"{chainage_m:.0f}",
            insert=(x + 2, axis_y + 15),
            font_size=7,
            font_family="Arial, sans-serif",
            fill="#666666",
            text_anchor="middle",
        )
        dwg.add(label)

    # Render segments (note segments shaded alternately)
    for seg_idx, segment in enumerate(layout.segments):
        start_x = segment.start_chainage_m * chainage_scale
        end_x = segment.end_chainage_m * chainage_scale
        seg_width = end_x - start_x

        # Alternating background
        if seg_idx % 2 == 0:
            seg_bg = dwg.rect(
                insert=(start_x, lane_y_start),
                size=(seg_width, canvas_height_mm - header_height - footer_height),
                fill="#f5f5f5",
                stroke="none",
            )
            dwg.add(seg_bg)

        # Groove tick marks
        for groove in segment.grooves:
            groove_x = groove.chainage_m * chainage_scale
            # Tick height proportional to depth (3-5 mm band)
            tick_height = groove.depth_m * 1000 * DEPTH_SCALE  # depth in mm
            tick_y_start = axis_y - tick_height / 2
            tick_y_end = axis_y + tick_height / 2

            groove_tick = dwg.line(
                start=(groove_x, tick_y_start),
                end=(groove_x, tick_y_end),
                stroke="#333333",
                stroke_width=0.5,
            )
            dwg.add(groove_tick)

    # Render transitions (diagonal hatching)
    for transition_idx, transition in enumerate(layout.transitions):
        start_x = transition.start_chainage_m * chainage_scale
        end_x = transition.end_chainage_m * chainage_scale
        trans_width = end_x - start_x

        if trans_width > 1:
            # Hatching pattern using lines
            num_hatches = max(1, int(trans_width / 2))
            for i in range(num_hatches):
                hatch_x = start_x + (i + 0.5) * trans_width / num_hatches
                hatch = dwg.line(
                    start=(hatch_x - 3, axis_y - 10),
                    end=(hatch_x + 3, axis_y + 10),
                    stroke="#cccccc",
                    stroke_width=1,
                    opacity=0.5,
                )
                dwg.add(hatch)

        if project.design_parameters.preserve_rests and transition_idx + 1 < len(layout.segments):
            previous = layout.segments[transition_idx]
            following = layout.segments[transition_idx + 1]
            if transition.length_m > 2 * max(
                previous.repetition_distance_m,
                following.repetition_distance_m,
            ):
                rest_line = dwg.line(
                    start=(start_x, axis_y - 14),
                    end=(end_x, axis_y - 14),
                    stroke="#8c969f",
                    stroke_width=1,
                    stroke_dasharray="3,3",
                )
                dwg.add(rest_line)
                rest_label = dwg.text(
                    "REST",
                    insert=((start_x + end_x) / 2, axis_y - 17),
                    font_size=7,
                    font_family="Arial, sans-serif",
                    fill="#68727c",
                    text_anchor="middle",
                )
                dwg.add(rest_label)

    # ===== FOOTER BLOCK =====
    footer_bg = dwg.rect(
        insert=(0, footer_y_start),
        size=(canvas_width_mm, footer_height),
        fill="#f8f8f8",
        stroke="#cccccc",
        stroke_width=1,
    )
    dwg.add(footer_bg)

    # Transformation log count
    trans_count = project.transformations.entry_count
    trans_text = (
        f"Transformation log: {trans_count} entries"
        if trans_count > 0
        else "Transformation log: none"
    )
    trans_label = dwg.text(
        trans_text,
        insert=(10, footer_y_start + 15),
        font_size=9,
        font_family="Arial, sans-serif",
        fill="#333333",
    )
    dwg.add(trans_label)

    # Warnings
    warn_count = len(project.constraints.warnings)
    warn_text = f"Warnings: {warn_count}" if warn_count > 0 else "Warnings: none"
    warn_label = dwg.text(
        warn_text,
        insert=(10, footer_y_start + 30),
        font_size=9,
        font_family="Arial, sans-serif",
        fill="#cc6600" if warn_count > 0 else "#333333",
    )
    dwg.add(warn_label)

    # Version
    version_text = f"This file was generated by audio-musical-road {project.software_version}"
    version_label = dwg.text(
        version_text,
        insert=(canvas_width_mm - 10, footer_y_start + footer_height - 5),
        font_size=8,
        font_family="Arial, sans-serif",
        fill="#999999",
        text_anchor="end",
    )
    dwg.add(version_label)

    # Write SVG and compute hash
    svg_string = dwg.tostring()
    svg_bytes = svg_string.encode("utf-8")

    # Compute hash
    sha256_hash = hashlib.sha256(svg_bytes).hexdigest()

    # Write to file
    path.write_bytes(svg_bytes)

    return sha256_hash
