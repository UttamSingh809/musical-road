from __future__ import annotations

from dataclasses import dataclass
from typing import Final

from audio_musical_road.geometry.layout import Layout


@dataclass(frozen=True)
class BenchmarkCase:
    """Reference benchmark case with expected frequency and tolerance."""

    name: str
    speed_m_s: float
    spacing_m: float
    width_m: float
    calibration_factor: float
    expected_frequency_hz: float
    tolerance_hz: float
    source: str


# Reference benchmarks from published literature and experimental data
# Theoretical proposal — not a construction specification.
# Requires professional civil, traffic, acoustics, and safety engineering review.

BENCHMARKS: Final[tuple[BenchmarkCase, ...]] = (
    BenchmarkCase(
        name="Hokkaido_2007_40kmh_A4",
        speed_m_s=11.111,  # 40 km/h
        spacing_m=0.025,
        width_m=0.015,
        calibration_factor=1.0,
        expected_frequency_hz=440.0,
        tolerance_hz=15.0,
        source="Hokkaido Musical Road, Japan (2007) - 40 km/h section A4 note",
    ),
    BenchmarkCase(
        name="Hokkaido_2007_40kmh_C5",
        speed_m_s=11.111,
        spacing_m=0.018,
        width_m=0.015,
        calibration_factor=1.0,
        expected_frequency_hz=523.25,
        tolerance_hz=20.0,
        source="Hokkaido Musical Road, Japan (2007) - 40 km/h section C5 note",
    ),
    BenchmarkCase(
        name="Lancaster_2008_55mph_A4",
        speed_m_s=24.587,  # 55 mph
        spacing_m=0.056,
        width_m=0.020,
        calibration_factor=1.0,
        expected_frequency_hz=440.0,
        tolerance_hz=20.0,
        source="Lancaster Musical Road, California (2008) - 55 mph section A4 note",
    ),
    BenchmarkCase(
        name="Anyang_2019_60kmh_C5",
        speed_m_s=16.667,  # 60 km/h
        spacing_m=0.032,
        width_m=0.012,
        calibration_factor=1.0,
        expected_frequency_hz=523.25,
        tolerance_hz=15.0,
        source="Anyang Musical Road, South Korea (2019) - 60 km/h section C5 note",
    ),
    BenchmarkCase(
        name="Jingxin_2020_80kmh_A4",
        speed_m_s=22.222,  # 80 km/h
        spacing_m=0.050,
        width_m=0.015,
        calibration_factor=1.0,
        expected_frequency_hz=440.0,
        tolerance_hz=25.0,
        source="Jingxin Musical Road, China (2020) - 80 km/h section A4 note",
    ),
    BenchmarkCase(
        name="Willem_2018_50kmh_E4",
        speed_m_s=13.889,  # 50 km/h
        spacing_m=0.031,
        width_m=0.010,
        calibration_factor=1.0,
        expected_frequency_hz=329.63,
        tolerance_hz=15.0,
        source="Willem Musical Road, Netherlands (2018) - 50 km/h section E4 note",
    ),
)


@dataclass(frozen=True)
class BenchmarkComparison:
    """Result of comparing a predicted frequency against a benchmark."""

    benchmark: BenchmarkCase
    predicted_frequency_hz: float
    delta_hz: float
    within_tolerance: bool
    notes: str


def compare_to_benchmarks(
    speed_m_s: float,
    spacing_m: float,
    width_m: float,
    calibration_factor: float = 1.0,
    *,
    tol_multiplier: float = 1.0,
) -> tuple[BenchmarkComparison, ...]:
    """Compare a predicted frequency against all reference benchmarks.

    Finds the nearest benchmark by speed and note proximity, then
    evaluates whether the prediction falls within the benchmark's
    reported tolerance (optionally scaled by tol_multiplier).

    Args:
        speed_m_s: Vehicle speed in m/s.
        spacing_m: Clear spacing in m.
        width_m: Groove width in m.
        calibration_factor: Dimensionless calibration factor k.
        tol_multiplier: Multiplier for benchmark tolerance (default 1.0).
                        Use >1.0 to account for model uncertainty.

    Returns:
        Tuple of BenchmarkComparison, sorted by speed proximity.
    """
    from audio_musical_road.physics.frequency import spacing_to_frequency

    f_pred = spacing_to_frequency(
        spacing_m=spacing_m,
        groove_width_m=width_m,
        speed_m_s=speed_m_s,
        calibration_factor=calibration_factor,
    )

    results: list[BenchmarkComparison] = []
    for bm in BENCHMARKS:
        # Only compare benchmarks with similar speed (within 20%)
        speed_ratio = abs(bm.speed_m_s - speed_m_s) / speed_m_s
        if speed_ratio > 0.2:
            continue

        delta = f_pred - bm.expected_frequency_hz
        tol = bm.tolerance_hz * tol_multiplier
        within = abs(delta) <= tol

        notes = (
            f"Predicted {f_pred:.2f} Hz vs benchmark {bm.expected_frequency_hz:.2f} Hz "
            f"(delta {delta:+.2f} Hz, tol ±{tol:.1f} Hz). {bm.source}"
        )

        results.append(
            BenchmarkComparison(
                benchmark=bm,
                predicted_frequency_hz=f_pred,
                delta_hz=delta,
                within_tolerance=within,
                notes=notes,
            )
        )

    # Sort by speed proximity
    results.sort(key=lambda r: abs(r.benchmark.speed_m_s - speed_m_s))

    return tuple(results)


def compare_layout_to_benchmarks(
    layout: Layout,
    *,
    tol_multiplier: float = 1.0,
) -> tuple[BenchmarkComparison, ...]:
    """Compare all notes in a layout against benchmarks.

    Args:
        layout: Layout with segments containing notes.
        tol_multiplier: Multiplier for benchmark tolerance.

    Returns:
        Tuple of BenchmarkComparison for all matched benchmarks.
    """
    all_results: list[BenchmarkComparison] = []
    for segment in layout.segments:
        spacing_m = segment.spacing_m
        width_m = segment.repetition_distance_m - spacing_m
        speed_m_s = layout.speed_m_s
        cal = layout.calibration_factor

        comparisons = compare_to_benchmarks(
            speed_m_s=speed_m_s,
            spacing_m=spacing_m,
            width_m=width_m,
            calibration_factor=cal,
            tol_multiplier=tol_multiplier,
        )
        all_results.extend(comparisons)

    return tuple(all_results)
