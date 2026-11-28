from __future__ import annotations

from audio_musical_road.geometry.grooves import Groove
from audio_musical_road.geometry.layout import Layout, Segment
from audio_musical_road.melody.schemas import MusicalEvent
from audio_musical_road.validation.fem_adapter import (
    DEFAULT_MATERIAL,
    FEMGroove,
    FEMMaterial,
    FEMPacket,
    create_fem_packet,
    create_fem_packets_from_layout,
    fem_packet_to_abaqus_input,
    fem_packet_to_ansys_input,
)


class TestFEMDataClasses:
    def test_fem_material_is_dataclass(self) -> None:
        from dataclasses import is_dataclass

        assert is_dataclass(FEMMaterial)

    def test_fem_material_fields(self) -> None:
        mat = FEMMaterial(
            name="Test",
            youngs_modulus_pa=1e9,
            poissons_ratio=0.3,
            density_kg_m3=2000.0,
        )
        assert mat.name == "Test"
        assert mat.youngs_modulus_pa == 1e9
        assert mat.poissons_ratio == 0.3
        assert mat.density_kg_m3 == 2000.0

    def test_fem_groove_is_dataclass(self) -> None:
        from dataclasses import is_dataclass

        assert is_dataclass(FEMGroove)

    def test_fem_packet_is_dataclass(self) -> None:
        from dataclasses import is_dataclass

        assert is_dataclass(FEMPacket)


class TestDefaultMaterial:
    def test_default_material_exists(self) -> None:
        assert DEFAULT_MATERIAL is not None
        assert DEFAULT_MATERIAL.name == "Asphalt_Concrete_Typical"
        assert DEFAULT_MATERIAL.youngs_modulus_pa == 3.0e9
        assert DEFAULT_MATERIAL.poissons_ratio == 0.35
        assert DEFAULT_MATERIAL.density_kg_m3 == 2350.0


class TestCreateFEMPacket:
    def test_create_fem_packet_basic(self) -> None:
        packet = create_fem_packet(
            segment_id="seg_0001",
            chainage_start_m=0.0,
            chainage_end_m=10.0,
            groove_width_m=0.024,
            groove_depth_m=0.004,
            groove_spacing_m=0.030,
            num_grooves=5,
            speed_m_s=13.889,
            calibration_factor=1.0,
        )
        assert packet.segment_id == "seg_0001"
        assert packet.chainage_start_m == 0.0
        assert packet.chainage_end_m == 10.0
        assert packet.groove_width_m == 0.024
        assert packet.groove_depth_m == 0.004
        assert packet.groove_spacing_m == 0.030
        assert packet.num_grooves == 5
        assert packet.speed_m_s == 13.889
        assert packet.calibration_factor == 1.0
        assert packet.material == DEFAULT_MATERIAL

    def test_create_fem_packet_custom_material(self) -> None:
        custom_mat = FEMMaterial(
            name="Custom_Asphalt",
            youngs_modulus_pa=4.0e9,
            poissons_ratio=0.30,
            density_kg_m3=2400.0,
        )
        packet = create_fem_packet(
            segment_id="seg_0001",
            chainage_start_m=0.0,
            chainage_end_m=10.0,
            groove_width_m=0.024,
            groove_depth_m=0.004,
            groove_spacing_m=0.030,
            num_grooves=5,
            speed_m_s=13.889,
            calibration_factor=1.0,
            material=custom_mat,
        )
        assert packet.material == custom_mat

    def test_assumptions_include_safety_banner(self) -> None:
        packet = create_fem_packet(
            segment_id="seg_0001",
            chainage_start_m=0.0,
            chainage_end_m=10.0,
            groove_width_m=0.024,
            groove_depth_m=0.004,
            groove_spacing_m=0.030,
            num_grooves=5,
            speed_m_s=13.889,
            calibration_factor=1.0,
        )
        assumptions_text = " ".join(packet.assumptions)
        assert "Theoretical proposal" in assumptions_text
        assert "not a construction specification" in assumptions_text.lower()
        assert "EXPORT ADAPTER ONLY" in assumptions_text

    def test_assumptions_include_model_limitations(self) -> None:
        packet = create_fem_packet(
            segment_id="seg_0001",
            chainage_start_m=0.0,
            chainage_end_m=10.0,
            groove_width_m=0.024,
            groove_depth_m=0.004,
            groove_spacing_m=0.030,
            num_grooves=5,
            speed_m_s=13.889,
            calibration_factor=1.0,
        )
        assumptions_text = " ".join(packet.assumptions)
        assert "rectangular" in assumptions_text.lower()
        assert "temperature" in assumptions_text.lower()
        assert "foundation" in assumptions_text.lower() or "subgrade" in assumptions_text.lower()


class TestCreateFEMPacketsFromLayout:
    def test_returns_one_packet_per_segment(self) -> None:
        segments = [
            Segment(
                segment_id="seg_0001",
                event=MusicalEvent(
                    id="note_1",
                    source="manual",
                    pitch_hz=440.0,
                    midi_note=69,
                    start_time_s=0.0,
                    duration_s=1.0,
                    confidence=1.0,
                    voicing_flag=True,
                    edited_by_user=False,
                ),
                start_chainage_m=0.0,
                end_chainage_m=10.0,
                spacing_m=0.030,
                repetition_distance_m=0.054,
                grooves=(
                    Groove(
                        chainage_m=1.0,
                        groove_width_m=0.024,
                        depth_m=0.004,
                        note_id="note_1",
                        predicted_frequency_hz=440.0,
                    ),
                    Groove(
                        chainage_m=2.0,
                        groove_width_m=0.024,
                        depth_m=0.004,
                        note_id="note_1",
                        predicted_frequency_hz=440.0,
                    ),
                ),
            ),
            Segment(
                segment_id="seg_0002",
                event=MusicalEvent(
                    id="note_2",
                    source="manual",
                    pitch_hz=493.88,
                    midi_note=71,
                    start_time_s=1.0,
                    duration_s=1.0,
                    confidence=1.0,
                    voicing_flag=True,
                    edited_by_user=False,
                ),
                start_chainage_m=10.0,
                end_chainage_m=20.0,
                spacing_m=0.027,
                repetition_distance_m=0.051,
                grooves=(
                    Groove(
                        chainage_m=11.0,
                        groove_width_m=0.024,
                        depth_m=0.004,
                        note_id="note_2",
                        predicted_frequency_hz=493.88,
                    ),
                ),
            ),
        ]

        layout = Layout(
            speed_m_s=13.889,
            groove_width_m=0.024,
            depth_m=0.004,
            calibration_factor=1.0,
            segments=tuple(segments),
            transitions=(),
            total_length_m=20.0,
        )

        packets = create_fem_packets_from_layout(layout)
        assert len(packets) == 2
        assert packets[0].segment_id == "seg_0001"
        assert packets[1].segment_id == "seg_0002"

    def test_packet_uses_layout_parameters(self) -> None:
        segments = [
            Segment(
                segment_id="seg_0001",
                event=MusicalEvent(
                    id="note_1",
                    source="manual",
                    pitch_hz=440.0,
                    midi_note=69,
                    start_time_s=0.0,
                    duration_s=1.0,
                    confidence=1.0,
                    voicing_flag=True,
                    edited_by_user=False,
                ),
                start_chainage_m=0.0,
                end_chainage_m=10.0,
                spacing_m=0.030,
                repetition_distance_m=0.054,
                grooves=(
                    Groove(
                        chainage_m=1.0,
                        groove_width_m=0.024,
                        depth_m=0.004,
                        note_id="note_1",
                        predicted_frequency_hz=440.0,
                    ),
                ),
            ),
        ]

        layout = Layout(
            speed_m_s=13.889,
            groove_width_m=0.024,
            depth_m=0.004,
            calibration_factor=1.0,
            segments=tuple(segments),
            transitions=(),
            total_length_m=10.0,
        )

        packets = create_fem_packets_from_layout(layout)
        assert packets[0].speed_m_s == 13.889
        assert packets[0].groove_width_m == 0.024
        assert packets[0].groove_depth_m == 0.004
        assert packets[0].calibration_factor == 1.0
        assert packets[0].groove_spacing_m == 0.030  # Uses segment.spacing_m
        assert packets[0].num_grooves == 1


class TestABAQUSExport:
    def test_abaqus_output_contains_material(self) -> None:
        packet = create_fem_packet(
            segment_id="seg_0001",
            chainage_start_m=0.0,
            chainage_end_m=10.0,
            groove_width_m=0.024,
            groove_depth_m=0.004,
            groove_spacing_m=0.030,
            num_grooves=5,
            speed_m_s=13.889,
            calibration_factor=1.0,
        )
        abaqus = fem_packet_to_abaqus_input(packet)
        assert "*Material" in abaqus
        assert "*Elastic" in abaqus
        assert "*Density" in abaqus
        assert "Asphalt_Concrete_Typical" in abaqus

    def test_abaqus_output_contains_safety_banner(self) -> None:
        packet = create_fem_packet(
            segment_id="seg_0001",
            chainage_start_m=0.0,
            chainage_end_m=10.0,
            groove_width_m=0.024,
            groove_depth_m=0.004,
            groove_spacing_m=0.030,
            num_grooves=5,
            speed_m_s=13.889,
            calibration_factor=1.0,
        )
        abaqus = fem_packet_to_abaqus_input(packet)
        assert "THEORETICAL PROPOSAL" in abaqus
        assert "NOT A CONSTRUCTION SPECIFICATION" in abaqus
        assert "EXPORT ADAPTER ONLY" in abaqus

    def test_abaqus_output_contains_geometry(self) -> None:
        packet = create_fem_packet(
            segment_id="seg_0001",
            chainage_start_m=0.0,
            chainage_end_m=10.0,
            groove_width_m=0.024,
            groove_depth_m=0.004,
            groove_spacing_m=0.030,
            num_grooves=5,
            speed_m_s=13.889,
            calibration_factor=1.0,
        )
        abaqus = fem_packet_to_abaqus_input(packet)
        assert "*Part" in abaqus
        assert "*Node" in abaqus
        assert "*Element" in abaqus

    def test_abaqus_output_mentions_user_must_define(self) -> None:
        packet = create_fem_packet(
            segment_id="seg_0001",
            chainage_start_m=0.0,
            chainage_end_m=10.0,
            groove_width_m=0.024,
            groove_depth_m=0.004,
            groove_spacing_m=0.030,
            num_grooves=5,
            speed_m_s=13.889,
            calibration_factor=1.0,
        )
        abaqus = fem_packet_to_abaqus_input(packet)
        assert "user must define" in abaqus.lower() or "USER MUST DEFINE" in abaqus


class TestANSYSExport:
    def test_ansys_output_contains_material(self) -> None:
        packet = create_fem_packet(
            segment_id="seg_0001",
            chainage_start_m=0.0,
            chainage_end_m=10.0,
            groove_width_m=0.024,
            groove_depth_m=0.004,
            groove_spacing_m=0.030,
            num_grooves=5,
            speed_m_s=13.889,
            calibration_factor=1.0,
        )
        ansys = fem_packet_to_ansys_input(packet)
        assert "MP,EX" in ansys
        assert "MP,PRXY" in ansys
        assert "MP,DENS" in ansys

    def test_ansys_output_contains_safety_banner(self) -> None:
        packet = create_fem_packet(
            segment_id="seg_0001",
            chainage_start_m=0.0,
            chainage_end_m=10.0,
            groove_width_m=0.024,
            groove_depth_m=0.004,
            groove_spacing_m=0.030,
            num_grooves=5,
            speed_m_s=13.889,
            calibration_factor=1.0,
        )
        ansys = fem_packet_to_ansys_input(packet)
        assert "THEORETICAL PROPOSAL" in ansys
        assert "NOT A CONSTRUCTION SPECIFICATION" in ansys
        assert "EXPORT ADAPTER ONLY" in ansys

    def test_ansys_output_contains_geometry(self) -> None:
        packet = create_fem_packet(
            segment_id="seg_0001",
            chainage_start_m=0.0,
            chainage_end_m=10.0,
            groove_width_m=0.024,
            groove_depth_m=0.004,
            groove_spacing_m=0.030,
            num_grooves=5,
            speed_m_s=13.889,
            calibration_factor=1.0,
        )
        ansys = fem_packet_to_ansys_input(packet)
        assert "RECTNG" in ansys
        assert "AADD" in ansys

    def test_ansys_output_mentions_user_must_define(self) -> None:
        packet = create_fem_packet(
            segment_id="seg_0001",
            chainage_start_m=0.0,
            chainage_end_m=10.0,
            groove_width_m=0.024,
            groove_depth_m=0.004,
            groove_spacing_m=0.030,
            num_grooves=5,
            speed_m_s=13.889,
            calibration_factor=1.0,
        )
        ansys = fem_packet_to_ansys_input(packet)
        assert "user must define" in ansys.lower() or "USER MUST DEFINE" in ansys
