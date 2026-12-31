"""SVG export for annotated road groove layouts."""

from __future__ import annotations

import hashlib
import math
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Protocol, cast

import svgwrite

import audio_musical_road
from audio_musical_road.geometry.layout import Layout, Segment
from audio_musical_road.project.schema import ProjectFile
from audio_musical_road.safety import get_safety_banner

CANVAS_WIDTH_PX = 1200
CANVAS_HEIGHT_PX = 360
LEFT_PAD_PX = 48
RIGHT_PAD_PX = 48
ROAD_WIDTH_PX = CANVAS_WIDTH_PX - LEFT_PAD_PX - RIGHT_PAD_PX

HEADER_TITLE_Y_PX = 28
HEADER_METADATA_Y_PX = 48
BANNER_X_PX = LEFT_PAD_PX
BANNER_Y_PX = 62
BANNER_WIDTH_PX = ROAD_WIDTH_PX
BANNER_HEIGHT_PX = 30
SEGMENT_STRIP_Y_PX = 118
SEGMENT_STRIP_HEIGHT_PX = 44
ROAD_Y_PX = 166
ROAD_HEIGHT_PX = 90
GROOVE_HEIGHT_PX = 56
CHAINAGE_AXIS_Y_PX = 272
FOOTER_DIVIDER_Y_PX = 318
FOOTER_TEXT_Y_PX = 342

FONT_SANS = "system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif"
FONT_MONO = "'JetBrains Mono', 'SFMono-Regular', Consolas, monospace"


class _SvgElement(Protocol):
    def add(self, element: _SvgElement) -> _SvgElement: ...

    def set_desc(
        self,
        title: str | None = None,
        desc: str | None = None,
    ) -> None: ...


class _SvgDrawing(Protocol):
    attribs: dict[str, str]

    def add(self, element: _SvgElement) -> _SvgElement: ...

    def g(self, **attributes: object) -> _SvgElement: ...

    def line(self, **attributes: object) -> _SvgElement: ...

    def rect(self, **attributes: object) -> _SvgElement: ...

    def set_metadata(self, xmldata: ET.Element) -> None: ...

    def text(self, text: str, **attributes: object) -> _SvgElement: ...

    def tostring(self) -> str: ...


def _format_speed_kmh(speed_m_s: float) -> str:
    """Format speed in km/h."""
    return f"{speed_m_s * 3.6:.1f}"


def _format_mm(value_m: float) -> str:
    """Format meters as millimetres with one decimal place."""
    return f"{value_m * 1000:.1f}"


def _format_date(iso_date: str) -> str:
    """Format an ISO timestamp as a date."""
    return iso_date.split("T")[0]


def _chainage_x(chainage_m: float, chainage_scale_px_m: float) -> float:
    """Map chainage in metres into the padded SVG road area."""
    return LEFT_PAD_PX + chainage_m * chainage_scale_px_m


def _choose_tick_interval(total_length_m: float) -> float:
    """Choose a 1/2/5 x 10^n ruler interval for approximately 5-10 ticks."""
    target_interval_m = total_length_m / 7
    magnitude_m = 10 ** math.floor(math.log10(target_interval_m))
    candidates_m = (
        magnitude_m,
        2 * magnitude_m,
        5 * magnitude_m,
        10 * magnitude_m,
    )
    return min(candidates_m, key=lambda interval_m: abs(total_length_m / interval_m - 7))


def _segment_frequency_hz(segment: Segment, layout: Layout) -> float:
    if segment.grooves:
        return segment.grooves[0].predicted_frequency_hz
    return segment.event.pitch_hz * layout.calibration_factor


def _add_segment_header(
    drawing: _SvgDrawing,
    segment: Segment,
    segment_index: int,
    layout: Layout,
    chainage_scale_px_m: float,
) -> None:
    start_x = _chainage_x(segment.start_chainage_m, chainage_scale_px_m)
    end_x = _chainage_x(segment.end_chainage_m, chainage_scale_px_m)
    segment_width_px = end_x - start_x
    frequency_hz = _segment_frequency_hz(segment, layout)
    repetition_mm = segment.repetition_distance_m * 1000
    groove_count = len(segment.grooves)
    tooltip = (
        f"{segment.segment_id} · {frequency_hz:.1f} Hz · "
        f"{repetition_mm:.1f} mm · {groove_count} grooves"
    )

    group = drawing.g(id=segment.segment_id)
    group.set_desc(title=tooltip)
    group.add(
        drawing.rect(
            insert=(start_x, SEGMENT_STRIP_Y_PX),
            size=(segment_width_px, SEGMENT_STRIP_HEIGHT_PX),
            fill="#f1f5f9" if segment_index % 2 == 0 else "#e0f2fe",
            stroke="#cbd5e1",
            stroke_width=1,
        )
    )

    title_text = (
        f"{segment.segment_id} · {frequency_hz:.0f} Hz"
        if segment_width_px >= 120
        else segment.segment_id
    )
    title = drawing.text(
        title_text,
        insert=((start_x + end_x) / 2, SEGMENT_STRIP_Y_PX + 17),
        font_size="11px",
        font_weight="bold",
        font_family=FONT_MONO,
        fill="#0f172a",
        text_anchor="middle",
    )
    group.add(title)

    if segment_width_px >= 145:
        details = f"{repetition_mm:.1f} mm · {groove_count} grooves"
        group.add(
            drawing.text(
                details,
                insert=((start_x + end_x) / 2, SEGMENT_STRIP_Y_PX + 34),
                font_size="10px",
                font_family=FONT_MONO,
                fill="#475569",
                text_anchor="middle",
            )
        )
    drawing.add(group)


def _add_rest_gaps(
    drawing: _SvgDrawing,
    layout: Layout,
    project: ProjectFile,
    chainage_scale_px_m: float,
) -> None:
    if not project.design_parameters.preserve_rests:
        return

    for transition_index, transition in enumerate(layout.transitions):
        if transition_index + 1 >= len(layout.segments):
            continue
        previous = layout.segments[transition_index]
        following = layout.segments[transition_index + 1]
        repetition_distance_m = max(
            previous.repetition_distance_m,
            following.repetition_distance_m,
        )
        if transition.length_m <= 2 * repetition_distance_m:
            continue

        start_x = _chainage_x(transition.start_chainage_m, chainage_scale_px_m)
        end_x = _chainage_x(transition.end_chainage_m, chainage_scale_px_m)
        gap_width_px = end_x - start_x
        gap_group = drawing.g()
        gap_group.set_desc(
            title=(
                f"Rest gap · {transition.length_m:.2f} m · "
                f"{previous.segment_id} to {following.segment_id}"
            )
        )
        gap_group.add(
            drawing.rect(
                insert=(start_x + 1, ROAD_Y_PX + 15),
                size=(max(0, gap_width_px - 2), ROAD_HEIGHT_PX - 30),
                fill="#e2e8f0",
                fill_opacity=0.28,
                stroke="#94a3b8",
                stroke_width=1,
                stroke_dasharray="4,4",
            )
        )
        if gap_width_px >= 96:
            rest_label = f"REST · {transition.length_m:.2f} m"
        elif gap_width_px >= 36:
            rest_label = "REST"
        else:
            rest_label = None
        if rest_label is not None:
            gap_group.add(
                drawing.text(
                    rest_label,
                    insert=((start_x + end_x) / 2, ROAD_Y_PX + 12),
                    font_size="10px",
                    font_family=FONT_MONO,
                    fill="#64748b",
                    text_anchor="middle",
                )
            )
        drawing.add(gap_group)


def _add_chainage_ruler(
    drawing: _SvgDrawing,
    total_length_m: float,
    chainage_scale_px_m: float,
) -> None:
    drawing.add(
        drawing.line(
            start=(LEFT_PAD_PX, CHAINAGE_AXIS_Y_PX),
            end=(CANVAS_WIDTH_PX - RIGHT_PAD_PX, CHAINAGE_AXIS_Y_PX),
            stroke="#64748b",
            stroke_width=1,
        )
    )
    tick_interval_m = _choose_tick_interval(total_length_m)
    tick_count = int(total_length_m / tick_interval_m)
    for tick_index in range(tick_count + 1):
        chainage_m = tick_index * tick_interval_m
        if chainage_m > total_length_m:
            break
        tick_x = _chainage_x(chainage_m, chainage_scale_px_m)
        drawing.add(
            drawing.line(
                start=(tick_x, CHAINAGE_AXIS_Y_PX - 4),
                end=(tick_x, CHAINAGE_AXIS_Y_PX + 4),
                stroke="#64748b",
                stroke_width=1,
            )
        )
        label_x = min(
            max(tick_x, LEFT_PAD_PX + 18),
            CANVAS_WIDTH_PX - RIGHT_PAD_PX - 18,
        )
        drawing.add(
            drawing.text(
                f"{chainage_m:g} m",
                insert=(label_x, 294),
                font_size="11px",
                font_family=FONT_MONO,
                fill="#334155",
                text_anchor="middle",
            )
        )

    drawing.add(
        drawing.text(
            f"Total: {total_length_m:.2f} m",
            insert=(CANVAS_WIDTH_PX - RIGHT_PAD_PX, 307),
            font_size="10px",
            font_family=FONT_MONO,
            fill="#64748b",
            text_anchor="end",
        )
    )


def render_svg(
    layout: Layout,
    project: ProjectFile,
    path: Path,
    *,
    overwrite: bool = False,
) -> str:
    """Render an annotated layout SVG and return its SHA-256 hex digest.

    The SVG uses a fixed 1200 x 360 px canvas. Groove and chainage positions
    are mapped from the existing layout without changing any geometry data.
    """
    if path.exists() and not overwrite:
        raise FileExistsError(f"File already exists: {path}")

    path.parent.mkdir(parents=True, exist_ok=True)
    total_length_m = layout.total_length_m if layout.total_length_m > 0 else 1.0
    chainage_scale_px_m = ROAD_WIDTH_PX / total_length_m

    drawing = cast(
        _SvgDrawing,
        svgwrite.Drawing(
            str(path),
            size=(f"{CANVAS_WIDTH_PX}px", f"{CANVAS_HEIGHT_PX}px"),
            viewBox=f"0 0 {CANVAS_WIDTH_PX} {CANVAS_HEIGHT_PX}",
            profile="full",
        ),
    )
    drawing.attribs["style"] = "background-color: #ffffff"

    metadata = ET.Element("metadata")
    metadata.text = get_safety_banner()
    drawing.set_metadata(metadata)

    drawing.add(
        drawing.text(
            "Audio-to-Musical-Road Layout Proposal",
            insert=(LEFT_PAD_PX, HEADER_TITLE_Y_PX),
            font_size="18px",
            font_weight="bold",
            font_family=FONT_SANS,
            fill="#0f172a",
        )
    )

    source_kind = project.source.kind
    speed_kmh = _format_speed_kmh(project.design_parameters.target_speed_m_s)
    width_mm = _format_mm(project.design_parameters.groove_width_m)
    depth_mm = _format_mm(project.design_parameters.groove_depth_m)
    created_date = _format_date(project.created_utc.isoformat())
    project_hash_prefix = project.project_hash[:12]
    rest_mode = "Preserved" if project.design_parameters.preserve_rests else "Packed"
    metadata_line = (
        f"{project_hash_prefix} · {created_date} · {source_kind} · "
        f"{speed_kmh} km/h · {width_mm} mm · {depth_mm} mm · "
        f"Rest mode: {rest_mode}"
    )
    drawing.add(
        drawing.text(
            metadata_line,
            insert=(LEFT_PAD_PX, HEADER_METADATA_Y_PX),
            font_size="12px",
            font_family=FONT_MONO,
            fill="#475569",
        )
    )

    drawing.add(
        drawing.rect(
            insert=(BANNER_X_PX, BANNER_Y_PX),
            size=(BANNER_WIDTH_PX, BANNER_HEIGHT_PX),
            rx=4,
            ry=4,
            fill="#fffbeb",
            stroke="#f59e0b",
            stroke_width=1,
        )
    )
    drawing.add(
        drawing.text(
            get_safety_banner(),
            insert=(CANVAS_WIDTH_PX / 2, BANNER_Y_PX + 19),
            font_size="11px",
            font_family=FONT_SANS,
            fill="#92400e",
            text_anchor="middle",
        )
    )

    for segment_index, segment in enumerate(layout.segments):
        _add_segment_header(
            drawing,
            segment,
            segment_index,
            layout,
            chainage_scale_px_m,
        )

    drawing.add(
        drawing.rect(
            insert=(LEFT_PAD_PX, ROAD_Y_PX),
            size=(ROAD_WIDTH_PX, ROAD_HEIGHT_PX),
            fill="#f8fafc",
            stroke="none",
        )
    )
    _add_rest_gaps(drawing, layout, project, chainage_scale_px_m)

    for edge_y in (ROAD_Y_PX, ROAD_Y_PX + ROAD_HEIGHT_PX):
        drawing.add(
            drawing.line(
                start=(LEFT_PAD_PX, edge_y),
                end=(CANVAS_WIDTH_PX - RIGHT_PAD_PX, edge_y),
                stroke="#94a3b8",
                stroke_width=1.5,
            )
        )
    drawing.add(
        drawing.line(
            start=(LEFT_PAD_PX, ROAD_Y_PX + ROAD_HEIGHT_PX / 2),
            end=(CANVAS_WIDTH_PX - RIGHT_PAD_PX, ROAD_Y_PX + ROAD_HEIGHT_PX / 2),
            stroke="#cbd5e1",
            stroke_width=1,
            stroke_dasharray="4,8",
        )
    )

    groove_y_start = ROAD_Y_PX + (ROAD_HEIGHT_PX - GROOVE_HEIGHT_PX) / 2
    groove_y_end = groove_y_start + GROOVE_HEIGHT_PX
    for segment in layout.segments:
        spacing_px = segment.repetition_distance_m * chainage_scale_px_m
        groove_stroke_width_px = min(1.4, max(0.35, spacing_px * 0.18))
        for groove in segment.grooves:
            groove_x = _chainage_x(groove.chainage_m, chainage_scale_px_m)
            drawing.add(
                drawing.line(
                    start=(groove_x, groove_y_start),
                    end=(groove_x, groove_y_end),
                    stroke="#1e293b",
                    stroke_width=groove_stroke_width_px,
                )
            )

    _add_chainage_ruler(drawing, total_length_m, chainage_scale_px_m)

    drawing.add(
        drawing.line(
            start=(LEFT_PAD_PX, FOOTER_DIVIDER_Y_PX),
            end=(CANVAS_WIDTH_PX - RIGHT_PAD_PX, FOOTER_DIVIDER_Y_PX),
            stroke="#e2e8f0",
            stroke_width=1,
        )
    )
    transformation_count = project.transformations.entry_count
    transformation_word = "entry" if transformation_count == 1 else "entries"
    transformation_text = (
        f"Transformation log: {transformation_count} {transformation_word}"
        if transformation_count
        else "Transformation log: none"
    )
    warning_count = len(project.constraints.warnings)
    warning_text = f"Warnings: {warning_count}" if warning_count else "Warnings: none"
    drawing.add(
        drawing.text(
            f"{transformation_text} · {warning_text}",
            insert=(LEFT_PAD_PX, FOOTER_TEXT_Y_PX),
            font_size="11px",
            font_family=FONT_SANS,
            fill="#b45309" if warning_count else "#475569",
        )
    )
    drawing.add(
        drawing.text(
            f"audio-musical-road {audio_musical_road.__version__}",
            insert=(CANVAS_WIDTH_PX - RIGHT_PAD_PX, FOOTER_TEXT_Y_PX),
            font_size="11px",
            font_family=FONT_MONO,
            fill="#64748b",
            text_anchor="end",
        )
    )

    svg_bytes = drawing.tostring().encode("utf-8")
    path.write_bytes(svg_bytes)
    return hashlib.sha256(svg_bytes).hexdigest()
