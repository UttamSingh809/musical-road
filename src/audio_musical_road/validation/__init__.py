"""Validation module for audio-musical-road.

Provides sensitivity analysis, uncertainty propagation, benchmark comparison,
FEM export adapter, and report generation.

Theoretical proposal — not a construction specification.
Requires professional civil, traffic, acoustics, and safety engineering review.
"""

from audio_musical_road.validation.benchmark import (
    BENCHMARKS,
    BenchmarkCase,
    BenchmarkComparison,
    compare_layout_to_benchmarks,
    compare_to_benchmarks,
)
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
from audio_musical_road.validation.report import (
    ValidationReport,
    generate_report,
    save_report,
)
from audio_musical_road.validation.sensitivity import (
    AnalyticalSensitivity,
    SensitivityResult,
    SensitivitySweep,
    compute_analytical_sensitivity,
    compute_rankings,
    interpret_sweep,
    sweep_depth,
    sweep_spacing,
    sweep_speed,
    sweep_width,
)
from audio_musical_road.validation.uncertainty import (
    UncertaintyResult,
    propagate_over_layout,
    propagate_uncertainty,
)

__all__ = [
    "BENCHMARKS",
    "DEFAULT_MATERIAL",
    "AnalyticalSensitivity",
    # Benchmark
    "BenchmarkCase",
    "BenchmarkComparison",
    "FEMGroove",
    # FEM Adapter
    "FEMMaterial",
    "FEMPacket",
    "SensitivityResult",
    # Sensitivity
    "SensitivitySweep",
    # Uncertainty
    "UncertaintyResult",
    # Report
    "ValidationReport",
    "compare_layout_to_benchmarks",
    "compare_to_benchmarks",
    "compute_analytical_sensitivity",
    "compute_rankings",
    "create_fem_packet",
    "create_fem_packets_from_layout",
    "fem_packet_to_abaqus_input",
    "fem_packet_to_ansys_input",
    "generate_report",
    "interpret_sweep",
    "propagate_over_layout",
    "propagate_uncertainty",
    "save_report",
    "sweep_depth",
    "sweep_spacing",
    "sweep_speed",
    "sweep_width",
]
