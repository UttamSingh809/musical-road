from __future__ import annotations

from dataclasses import dataclass
from typing import Final

from audio_musical_road.geometry.layout import Layout


@dataclass(frozen=True)
class FEMMaterial:
    """Material properties for FEM export."""

    name: str
    youngs_modulus_pa: float  # E
    poissons_ratio: float  # nu (Poisson's ratio)
    density_kg_m3: float  # rho (density)


@dataclass(frozen=True)
class FEMGroove:
    """Single groove for FEM mesh input."""

    chainage_m: float
    width_m: float
    depth_m: float
    spacing_m: float  # Clear spacing to next groove


@dataclass(frozen=True)
class FEMPacket:
    """Complete FEM input packet for a segment."""

    segment_id: str
    chainage_start_m: float
    chainage_end_m: float
    groove_width_m: float
    groove_depth_m: float
    groove_spacing_m: float  # Clear spacing
    num_grooves: int
    material: FEMMaterial
    speed_m_s: float
    calibration_factor: float
    assumptions: tuple[str, ...]


# Default pavement material (asphalt concrete, typical values)
# Theoretical proposal — not a construction specification.
# Requires professional civil, traffic, acoustics, and safety engineering review.
DEFAULT_MATERIAL: Final[FEMMaterial] = FEMMaterial(
    name="Asphalt_Concrete_Typical",
    youngs_modulus_pa=3.0e9,  # 3 GPa
    poissons_ratio=0.35,
    density_kg_m3=2350.0,
)


def create_fem_packet(
    segment_id: str,
    chainage_start_m: float,
    chainage_end_m: float,
    groove_width_m: float,
    groove_depth_m: float,
    groove_spacing_m: float,
    num_grooves: int,
    speed_m_s: float,
    calibration_factor: float,
    material: FEMMaterial | None = None,
) -> FEMPacket:
    """Create a FEM input packet for a single road segment.

    This is an EXPORT ADAPTER ONLY. It does NOT run simulations,
    does NOT invoke solvers, and does NOT validate results.
    Output is intended for import into ABAQUS, ANSYS, or similar.

    Args:
        segment_id: Unique segment identifier.
        chainage_start_m: Start chainage in m.
        chainage_end_m: End chainage in m.
        groove_width_m: Groove width in m.
        groove_depth_m: Groove depth in m.
        groove_spacing_m: Clear spacing between grooves in m.
        num_grooves: Number of complete grooves in segment.
        speed_m_s: Vehicle speed in m/s.
        calibration_factor: Dimensionless calibration factor k.
        material: Pavement material properties (defaults to typical asphalt).

    Returns:
        FEMPacket with all data needed for FEM mesh generation.
    """
    if material is None:
        material = DEFAULT_MATERIAL

    assumptions = (
        "Theoretical proposal — not a construction specification. "
        "Requires professional civil, traffic, acoustics, and safety engineering review.",
        "This packet is an EXPORT ADAPTER ONLY. It does not run simulations, "
        "invoke solvers, or validate results.",
        "Material properties are typical values; site-specific testing required.",
        "Groove geometry assumes rectangular cross-section; actual profile may vary.",
        "Vehicle speed is constant; no acceleration/deceleration modeled.",
        "Temperature effects on material stiffness not included.",
        "Tire-pavement contact modeled as point excitation; actual contact patch is distributed.",
        "Foundation/subgrade not modeled; assumes rigid base.",
    )

    return FEMPacket(
        segment_id=segment_id,
        chainage_start_m=chainage_start_m,
        chainage_end_m=chainage_end_m,
        groove_width_m=groove_width_m,
        groove_depth_m=groove_depth_m,
        groove_spacing_m=groove_spacing_m,
        num_grooves=num_grooves,
        material=material,
        speed_m_s=speed_m_s,
        calibration_factor=calibration_factor,
        assumptions=assumptions,
    )


def create_fem_packets_from_layout(
    layout: Layout,
    material: FEMMaterial | None = None,
) -> tuple[FEMPacket, ...]:
    """Create FEM packets for all segments in a layout.

    Args:
        layout: Layout with segments containing notes and grooves.
        material: Pavement material properties (defaults to typical asphalt).

    Returns:
        Tuple of FEMPacket, one per segment.
    """
    packets: list[FEMPacket] = []
    for segment in layout.segments:
        # Compute clear spacing from repetition distance and groove width
        groove_spacing_m = segment.repetition_distance_m - segment.spacing_m
        # Wait - spacing_m IS the clear spacing. Let me re-check.
        # In layout.py: spacing_m = frequency_to_spacing(...) which returns clear spacing
        # repetition_distance_m = spacing_m + groove_width_m
        # So clear spacing = spacing_m
        groove_spacing_m = segment.spacing_m

        packet = create_fem_packet(
            segment_id=segment.segment_id,
            chainage_start_m=segment.start_chainage_m,
            chainage_end_m=segment.end_chainage_m,
            groove_width_m=layout.groove_width_m,
            groove_depth_m=layout.depth_m,
            groove_spacing_m=groove_spacing_m,
            num_grooves=len(segment.grooves),
            speed_m_s=layout.speed_m_s,
            calibration_factor=layout.calibration_factor,
            material=material,
        )
        packets.append(packet)

    return tuple(packets)


def fem_packet_to_abaqus_input(packet: FEMPacket) -> str:
    """Generate ABAQUS input file snippet for a FEM packet.

    This generates a minimal keyword deck for a 2D plane-strain model
    with periodic grooves. User must add boundary conditions, loads,
    and analysis steps.

    Args:
        packet: FEMPacket to convert.

    Returns:
        ABAQUS input file content as string.
    """
    lines = [
        "** ABAQUS Input for Musical Road Groove Segment",
        f"** Segment: {packet.segment_id}",
        f"** Chainage: {packet.chainage_start_m:.3f} to {packet.chainage_end_m:.3f} m",
        f"** Speed: {packet.speed_m_s:.3f} m/s",
        f"** Calibration: {packet.calibration_factor}",
        "**",
        "** THEORETICAL PROPOSAL — NOT A CONSTRUCTION SPECIFICATION.",
        "** Requires professional civil, traffic, acoustics, and safety engineering review.",
        "** This is an EXPORT ADAPTER ONLY. Does not run simulations or validate results.",
        "**",
        "",
        "** Material",
        f"*Material, name={packet.material.name}",
        "*Elastic",
        f"{packet.material.youngs_modulus_pa:.3e}, {packet.material.poissons_ratio}",
        "*Density",
        f"{packet.material.density_kg_m3:.3f}",
        "",
        "** Geometry (periodic unit cell: one groove + spacing)",
        f"** Cell width = groove_width + groove_spacing = "
        f"{packet.groove_width_m + packet.groove_spacing_m:.6f} m",
        "*Part, name=Pavement",
        "*Node",
        "1, 0.0, 0.0",
        f"2, {packet.groove_width_m:.6f}, 0.0",
        f"3, {packet.groove_width_m:.6f}, {packet.groove_depth_m:.6f}",
        f"4, 0.0, {packet.groove_depth_m:.6f}",
        f"5, {packet.groove_width_m + packet.groove_spacing_m:.6f}, 0.0",
        f"6, {packet.groove_width_m + packet.groove_spacing_m:.6f}, {packet.groove_depth_m:.6f}",
        "*Element, type=CPE4",
        "1, 1, 2, 3, 4",
        "2, 2, 5, 6, 3",
        "",
        "** Periodic boundary conditions (user must define)",
        "** *Equation",
        "** ...",
        "",
        "** Load (user must define: moving harmonic point load)",
        "** *Amplitude, name=Harmonic",
        "** ...",
        "** *Dload",
        "** ...",
        "",
        "** Analysis steps (user must define)",
        "** *Step, name=Frequency",
        "** *Frequency, eigensolver=Lanczos",
        "** ...",
        "** *End Step",
        "",
        f"** Total grooves in segment: {packet.num_grooves}",
        f"** Recommended model length: {packet.num_grooves} unit cells for periodic analysis",
    ]

    return "\n".join(lines)


def fem_packet_to_ansys_input(packet: FEMPacket) -> str:
    """Generate ANSYS APDL input file snippet for a FEM packet.

    Args:
        packet: FEMPacket to convert.

    Returns:
        ANSYS APDL input file content as string.
    """
    lines = [
        "! ANSYS APDL Input for Musical Road Groove Segment",
        f"! Segment: {packet.segment_id}",
        f"! Chainage: {packet.chainage_start_m:.3f} to {packet.chainage_end_m:.3f} m",
        f"! Speed: {packet.speed_m_s:.3f} m/s",
        f"! Calibration: {packet.calibration_factor}",
        "!",
        "! THEORETICAL PROPOSAL — NOT A CONSTRUCTION SPECIFICATION.",
        "! Requires professional civil, traffic, acoustics, and safety engineering review.",
        "! This is an EXPORT ADAPTER ONLY. Does not run simulations or validate results.",
        "!",
        "",
        "/PREP7",
        "",
        "! Material",
        f"MP,EX,{packet.material.name},{packet.material.youngs_modulus_pa:.3e}",
        f"MP,PRXY,{packet.material.name},{packet.material.poissons_ratio}",
        f"MP,DENS,{packet.material.name},{packet.material.density_kg_m3:.3f}",
        "",
        "! Geometry (periodic unit cell)",
        f"! Cell width = {packet.groove_width_m + packet.groove_spacing_m:.6f} m",
        "RECTNG,0,0,0,0," + f"{packet.groove_width_m:.6f},{-packet.groove_depth_m:.6f}",
        "RECTNG,"
        + f"{packet.groove_width_m:.6f},0,0,0,"
        + f"{packet.groove_width_m + packet.groove_spacing_m:.6f},{-packet.groove_depth_m:.6f}",
        "AADD,1,2",
        "",
        "! Mesh (user must define element size)",
        "! ESIZE,...",
        "! AMESH,ALL",
        "",
        "! Periodic BCs (user must define)",
        "! CP,...",
        "",
        "! Load and analysis (user must define)",
        "! FINISH",
        "! /SOLU",
        "! ANTYPE,MODAL",
        "! ...",
        "",
        f"! Total grooves in segment: {packet.num_grooves}",
    ]

    return "\n".join(lines)
