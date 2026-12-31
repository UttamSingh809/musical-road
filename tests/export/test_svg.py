from __future__ import annotations

import xml.etree.ElementTree as ET
from pathlib import Path

from audio_musical_road import __version__
from audio_musical_road.export.svg import render_svg
from audio_musical_road.geometry.grooves import Groove
from audio_musical_road.geometry.layout import Layout, Segment, Transition
from audio_musical_road.melody.schemas import MusicalEvent
from audio_musical_road.project.schema import load_project
from audio_musical_road.safety import get_safety_banner

SVG_NS = "{http://www.w3.org/2000/svg}"
CANVAS_WIDTH = 1200
CANVAS_HEIGHT = 360


def _manual_event(event_id: str, pitch_hz: float, start_time_s: float) -> MusicalEvent:
    return MusicalEvent(
        id=event_id,
        source="manual",
        pitch_hz=pitch_hz,
        midi_note=None,
        start_time_s=start_time_s,
        duration_s=1.0,
        confidence=1.0,
        voicing_flag=True,
        edited_by_user=True,
    )


def _layout() -> Layout:
    event1 = _manual_event("evt_0001", 392.0, 0.0)
    event2 = _manual_event("evt_0002", 440.0, 2.0)
    repetition1_m = 0.04
    repetition2_m = 0.05
    grooves1 = tuple(
        Groove(
            chainage_m=index * repetition1_m,
            groove_width_m=0.024,
            depth_m=0.004,
            note_id=event1.id,
            predicted_frequency_hz=392.0,
        )
        for index in range(100)
    )
    grooves2 = tuple(
        Groove(
            chainage_m=6.0 + index * repetition2_m,
            groove_width_m=0.024,
            depth_m=0.004,
            note_id=event2.id,
            predicted_frequency_hz=440.0,
        )
        for index in range(80)
    )
    return Layout(
        speed_m_s=16.0,
        groove_width_m=0.024,
        depth_m=0.004,
        calibration_factor=1.0,
        segments=(
            Segment(
                segment_id="seg_0001",
                event=event1,
                start_chainage_m=0.0,
                end_chainage_m=4.0,
                spacing_m=0.016,
                repetition_distance_m=repetition1_m,
                grooves=grooves1,
            ),
            Segment(
                segment_id="seg_0002",
                event=event2,
                start_chainage_m=6.0,
                end_chainage_m=10.0,
                spacing_m=0.026,
                repetition_distance_m=repetition2_m,
                grooves=grooves2,
            ),
        ),
        transitions=(
            Transition(
                from_segment_id="seg_0001",
                to_segment_id="seg_0002",
                start_chainage_m=4.0,
                end_chainage_m=6.0,
                length_m=2.0,
            ),
        ),
        total_length_m=10.0,
    )


def _load_project():
    return load_project(Path("examples/reference_project/project.json"))


def _render(tmp_path: Path, project=None) -> ET.Element:
    output_path = tmp_path / "preview.svg"
    render_svg(_layout(), project or _load_project(), output_path)
    return ET.parse(output_path).getroot()


def _svg_texts(root: ET.Element) -> list[ET.Element]:
    return root.findall(f".//{SVG_NS}text")


def test_svg_has_padded_geometry_readable_text_and_valid_xml(tmp_path: Path) -> None:
    root = _render(tmp_path)
    assert root.attrib["viewBox"] == "0 0 1200 360"
    assert root.attrib["style"] == "background-color: #ffffff"

    texts = _svg_texts(root)
    assert texts
    for text in texts:
        font_size = text.attrib["font-size"]
        assert font_size.endswith("px")
        assert float(font_size.removesuffix("px")) >= 10
        assert float(text.attrib["y"]) < CANVAS_HEIGHT

    for element in root.iter():
        for coordinate_name in ("x", "x1", "x2", "cx"):
            coordinate = element.attrib.get(coordinate_name)
            if coordinate is not None:
                coordinate_x = float(coordinate)
                assert coordinate_x not in (0.0, CANVAS_WIDTH)

    groove_lines = [
        line for line in root.findall(f".//{SVG_NS}line") if line.attrib.get("stroke") == "#1e293b"
    ]
    assert len(groove_lines) == sum(len(segment.grooves) for segment in _layout().segments)
    assert all(
        abs(float(line.attrib["y2"]) - float(line.attrib["y1"])) >= 40 for line in groove_lines
    )


def test_svg_keeps_safety_metadata_labels_warning_count_and_package_version(
    tmp_path: Path,
) -> None:
    project = _load_project()
    project_with_warning = project.model_copy(
        update={
            "constraints": project.constraints.model_copy(
                update={"warnings": ("Review the theoretical proposal.",)}
            )
        }
    )
    root = _render(tmp_path, project_with_warning)

    metadata_text = [element.text for element in root.iter(f"{SVG_NS}metadata") if element.text]
    assert get_safety_banner() in metadata_text

    visible_banner = next(text for text in _svg_texts(root) if text.text == get_safety_banner())
    banner_box = next(
        rect for rect in root.findall(f".//{SVG_NS}rect") if rect.attrib.get("fill") == "#fffbeb"
    )
    banner_y = float(banner_box.attrib["y"])
    banner_height = float(banner_box.attrib["height"])
    banner_text_y = float(visible_banner.attrib["y"])
    assert banner_y < banner_text_y < banner_y + banner_height

    visible_text = [text.text or "" for text in _svg_texts(root)]
    joined_text = "\n".join(visible_text)
    assert project.project_hash[:12] in joined_text
    assert project.created_utc.date().isoformat() in joined_text
    assert project.source.kind in joined_text
    assert "60.0 km/h" in joined_text
    assert "24.0 mm" in joined_text
    assert "4.0 mm" in joined_text
    assert "Rest mode: Packed" in joined_text
    assert "seg_0001 · 392 Hz" in joined_text
    assert "40.0 mm · 100 grooves" in joined_text
    assert "Warnings: 1" in joined_text
    assert f"audio-musical-road {__version__}" in joined_text


def test_svg_labels_preserved_rest_gap_without_changing_groove_data(tmp_path: Path) -> None:
    project = _load_project()
    preserved_project = project.model_copy(
        update={
            "design_parameters": project.design_parameters.model_copy(
                update={"preserve_rests": True}
            )
        }
    )
    root = _render(tmp_path, preserved_project)
    visible_text = [text.text or "" for text in _svg_texts(root)]

    assert "REST · 2.00 m" in visible_text
    assert (
        sum(line.attrib.get("stroke") == "#1e293b" for line in root.findall(f".//{SVG_NS}line"))
        == 180
    )
    assert any(
        title.text is not None and "seg_0002 · 440.0 Hz" in title.text
        for title in root.findall(f".//{SVG_NS}title")
    )
