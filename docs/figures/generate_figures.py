from __future__ import annotations

import math
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.lines import Line2D

from audio_musical_road.constraints.rules import DesignParameters
from audio_musical_road.geometry.layout import MIN_REST_GAP_S, Layout, compile_layout
from audio_musical_road.melody.pitch import midi_to_hz
from audio_musical_road.melody.schemas import Melody, MusicalEvent
from audio_musical_road.physics.calibration import DEFAULT_CALIBRATION_FACTOR
from audio_musical_road.physics.frequency import (
    frequency_to_spacing,
    repetition_distance_m,
    spacing_to_frequency,
)
from audio_musical_road.physics.units import (
    DEFAULT_GROOVE_DEPTH_M,
    DEFAULT_GROOVE_WIDTH_M,
    kmh_to_m_s,
    m_s_to_kmh,
)

DPI = 160
SAFETY_NOTICE = "Theoretical proposal — not a construction specification"
INK = "#0f172a"
SLATE = "#475569"
MUTED = "#64748b"
GRID = "#e2e8f0"
BLUE = "#0369a1"
SKY = "#38bdf8"
AMBER = "#b45309"
EMERALD = "#047857"
ROSE = "#be123c"
WHITE = "#ffffff"


def _design_parameters() -> DesignParameters:
    return DesignParameters(
        target_speed_m_s=kmh_to_m_s(60.0),
        groove_width_m=DEFAULT_GROOVE_WIDTH_M,
        groove_depth_m=DEFAULT_GROOVE_DEPTH_M,
        road_length_budget_m=None,
    )


def _configure_matplotlib() -> None:
    matplotlib.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "font.size": 9,
            "axes.titlesize": 13,
            "axes.titleweight": "bold",
            "axes.labelsize": 9,
            "axes.labelcolor": SLATE,
            "axes.edgecolor": "#cbd5e1",
            "axes.linewidth": 0.8,
            "xtick.color": SLATE,
            "ytick.color": SLATE,
            "svg.fonttype": "path",
            "svg.hashsalt": "audio-musical-road-m15",
            "savefig.facecolor": WHITE,
            "figure.facecolor": WHITE,
        }
    )


def _finish_figure(fig: plt.Figure, stem: str) -> None:
    output_dir = Path(__file__).resolve().parent
    fig.savefig(
        output_dir / f"{stem}.png",
        format="png",
        dpi=DPI,
        facecolor=WHITE,
        metadata={"Software": "audio-musical-road M15 figure generator"},
    )
    fig.savefig(
        output_dir / f"{stem}.svg",
        format="svg",
        dpi=DPI,
        facecolor=WHITE,
        metadata={
            "Creator": "audio-musical-road M15 figure generator",
            "Date": None,
        },
    )
    plt.close(fig)


def _add_safety_footer(fig: plt.Figure) -> None:
    fig.text(
        0.5,
        0.018,
        SAFETY_NOTICE,
        ha="center",
        va="bottom",
        fontsize=8,
        color=SLATE,
    )


def _repetition_distance_mm(
    frequency_hz: float,
    speed_m_s: float,
    groove_width_m: float,
) -> float:
    spacing_m = frequency_to_spacing(
        frequency_hz=frequency_hz,
        speed_m_s=speed_m_s,
        groove_width_m=groove_width_m,
        calibration_factor=DEFAULT_CALIBRATION_FACTOR,
    )
    return repetition_distance_m(spacing_m, groove_width_m) * 1000.0


def _make_feasibility_envelope() -> None:
    params = _design_parameters()
    speed_min_kmh = m_s_to_kmh(params.speed_min_m_s)
    speed_max_kmh = m_s_to_kmh(params.speed_max_m_s)
    speed_values_kmh = np.linspace(speed_min_kmh * 0.75, speed_max_kmh, 241)
    speed_values_m_s = np.asarray([kmh_to_m_s(float(value)) for value in speed_values_kmh])
    frequency_values_hz = np.linspace(midi_to_hz(60), midi_to_hz(79), 260)
    repetition_mm = (
        DEFAULT_CALIBRATION_FACTOR
        * speed_values_m_s[np.newaxis, :]
        / frequency_values_hz[:, np.newaxis]
        * 1000.0
    )

    color_map = LinearSegmentedColormap.from_list(
        "road_repetition_distance",
        ["#fda4af", "#fde68a", "#bae6fd", "#0369a1"],
    )
    fig, ax = plt.subplots(figsize=(11.5, 6.2))
    image = ax.pcolormesh(
        speed_values_kmh,
        frequency_values_hz,
        repetition_mm,
        shading="auto",
        cmap=color_map,
        vmin=15,
        vmax=60,
        rasterized=True,
    )

    floor_mm = params.min_repetition_distance_m * 1000.0
    ax.contour(
        speed_values_kmh,
        frequency_values_hz,
        repetition_mm,
        levels=[floor_mm],
        colors=[AMBER],
        linewidths=2.1,
        linestyles="--",
    )
    width_mm = DEFAULT_GROOVE_WIDTH_M * 1000.0
    ax.contour(
        speed_values_kmh,
        frequency_values_hz,
        repetition_mm,
        levels=[width_mm],
        colors=[ROSE],
        linewidths=1.25,
        linestyles=":",
    )
    ax.axvspan(
        speed_values_kmh[0],
        speed_min_kmh,
        color="#cbd5e1",
        alpha=0.42,
        zorder=1,
    )

    colorbar = fig.colorbar(image, ax=ax, pad=0.025)
    colorbar.set_label("Repetition distance (mm)")
    colorbar.set_ticks([15, 20, 24, 30, 35, 40, 50, 60])

    note_ticks = [60, 64, 67, 69, 71, 72, 76, 79]
    note_names = ["C4", "E4", "G4", "A4", "B4", "C5", "E5", "G5"]
    ax.set_yticks(
        [midi_to_hz(midi) for midi in note_ticks],
        [
            f"{name} · {midi_to_hz(midi):.2f} Hz"
            for name, midi in zip(note_names, note_ticks, strict=True)
        ],
    )
    ax.set_xlim(speed_values_kmh[0], speed_max_kmh)
    ax.set_ylim(frequency_values_hz[0], frequency_values_hz[-1])
    ax.set_xlabel("Vehicle speed (km/h)")
    ax.set_ylabel("Pitch (12-tone equal temperament)")
    ax.set_xticks(np.arange(30, 61, 5))
    ax.grid(color=GRID, linewidth=0.55, alpha=0.85)
    ax.set_axisbelow(True)
    ax.set_title("Repetition-distance feasibility envelope", loc="left", pad=12)

    boundary_frequency_hz = (
        DEFAULT_CALIBRATION_FACTOR * params.speed_max_m_s / params.min_repetition_distance_m
    )
    ax.text(
        0.015,
        0.965,
        f"At 60 km/h, the 30 mm boundary is {boundary_frequency_hz:.1f} Hz.",
        transform=ax.transAxes,
        ha="left",
        va="top",
        color=INK,
        fontsize=8.5,
        bbox={"boxstyle": "round,pad=0.35", "facecolor": WHITE, "edgecolor": GRID},
    )
    ax.text(
        0.015,
        0.035,
        f"Below {speed_min_kmh:.0f} km/h is outside HC01. "
        f"The dotted {width_mm:.0f} mm contour marks non-positive clear spacing.",
        transform=ax.transAxes,
        ha="left",
        va="bottom",
        color=SLATE,
        fontsize=8,
    )

    note_details = [
        ("G4", 67, 0),
        ("A4", 69, -4),
        ("B4", 71, 5),
        ("C5", 72, -6),
        ("E5", 76, 0),
    ]
    for name, midi, offset_y in note_details:
        frequency_hz = midi_to_hz(midi)
        pitch_mm = _repetition_distance_mm(
            frequency_hz,
            params.speed_max_m_s,
            DEFAULT_GROOVE_WIDTH_M,
        )
        clears_floor = pitch_mm >= floor_mm
        ax.scatter(
            [speed_max_kmh],
            [frequency_hz],
            s=34,
            color=EMERALD if clears_floor else ROSE,
            edgecolors=WHITE,
            linewidths=0.8,
            zorder=5,
            clip_on=False,
        )
        ax.annotate(
            f"{name} · {frequency_hz:.2f} Hz · {pitch_mm:.1f} mm",
            xy=(speed_max_kmh, frequency_hz),
            xytext=(-8, offset_y),
            textcoords="offset points",
            ha="right",
            va="center",
            fontsize=7.4,
            color=INK,
            annotation_clip=False,
        )

    ax.legend(
        handles=[
            Line2D([0], [0], color=AMBER, lw=2.1, ls="--", label="30 mm hard floor (HC04)"),
            Line2D([0], [0], color=ROSE, lw=1.25, ls=":", label="Groove-width limit"),
        ],
        loc="upper right",
        frameon=True,
        framealpha=0.96,
        edgecolor=GRID,
        fontsize=8,
    )
    fig.text(
        0.5,
        0.943,
        "Core model: f = k·v/(s+w), k = "
        f"{DEFAULT_CALIBRATION_FACTOR:.1f}; color shows target repetition distance",
        ha="center",
        va="center",
        color=SLATE,
        fontsize=8.5,
    )
    _add_safety_footer(fig)
    fig.tight_layout(rect=(0.01, 0.065, 0.99, 0.925))
    _finish_figure(fig, "feasibility_envelope")


def _sample_melody() -> Melody:
    notes = ((67, 0.0), (69, 0.6), (71, 1.2), (72, 1.8))
    events = [
        MusicalEvent(
            id=f"note-{midi}",
            source="manual",
            pitch_hz=midi_to_hz(midi),
            midi_note=midi,
            start_time_s=start_time_s,
            duration_s=0.5,
            confidence=1.0,
            voicing_flag=True,
            edited_by_user=False,
        )
        for midi, start_time_s in notes
    ]
    return Melody(melody_id="m15-g4-a4-b4-c5", source="manual", events=events)


def _sample_layouts() -> tuple[Layout, Layout]:
    melody = _sample_melody()
    speed_m_s = _design_parameters().speed_max_m_s
    common = {
        "melody": melody,
        "speed_m_s": speed_m_s,
        "groove_width_m": DEFAULT_GROOVE_WIDTH_M,
        "depth_m": DEFAULT_GROOVE_DEPTH_M,
        "calibration_factor": DEFAULT_CALIBRATION_FACTOR,
    }
    return (
        compile_layout(**common, preserve_rests=False),
        compile_layout(**common, preserve_rests=True),
    )


def _draw_layout_row(
    ax: plt.Axes,
    layout: Layout,
    *,
    preserve_rests: bool,
    xmax_m: float,
) -> None:
    segment_colors = ("#e0f2fe", "#dbeafe", "#dcfce7", "#fef3c7")
    ax.set_ylim(0, 1)
    ax.set_xlim(0, xmax_m)
    ax.set_yticks([])
    ax.set_facecolor("#f8fafc")
    ax.grid(axis="x", color=GRID, linewidth=0.55)
    ax.set_axisbelow(True)

    for index, segment in enumerate(layout.segments):
        color = segment_colors[index % len(segment_colors)]
        start_m = segment.start_chainage_m
        end_m = segment.end_chainage_m
        ax.axvspan(start_m, end_m, ymin=0.26, ymax=0.76, color=color, zorder=2)
        groove_chainages_m = [groove.chainage_m for groove in segment.grooves]
        ax.vlines(
            groove_chainages_m,
            0.29,
            0.73,
            color="#334155",
            linewidth=0.42,
            alpha=0.78,
            zorder=3,
        )
        note_name = ("G4", "A4", "B4", "C5")[index]
        ax.text(
            (start_m + end_m) / 2,
            0.84,
            f"{note_name} · {segment.event.pitch_hz:.2f} Hz",
            ha="center",
            va="center",
            fontsize=8,
            fontweight="bold",
            color=INK,
        )

    for transition in layout.transitions:
        if transition.length_m <= 0:
            continue
        start_m = transition.start_chainage_m
        end_m = transition.end_chainage_m
        ax.axvspan(
            start_m,
            end_m,
            ymin=0.26,
            ymax=0.76,
            facecolor="#fef3c7" if preserve_rests else "#e2e8f0",
            edgecolor=AMBER if preserve_rests else "#94a3b8",
            linewidth=0.6,
            hatch="///" if preserve_rests else None,
            alpha=0.9,
            zorder=2,
        )
        if preserve_rests and transition.length_m >= (layout.speed_m_s * MIN_REST_GAP_S):
            ax.text(
                (start_m + end_m) / 2,
                0.16,
                f"REST · {transition.length_m:.2f} m",
                ha="center",
                va="center",
                fontsize=7.5,
                color=AMBER,
                fontweight="bold",
            )


def _make_packed_vs_rests() -> tuple[float, float]:
    packed_layout, preserved_layout = _sample_layouts()
    max_length_m = max(packed_layout.total_length_m, preserved_layout.total_length_m)
    xmax_m = math.ceil(max_length_m / 5.0) * 5.0
    fig, axes = plt.subplots(2, 1, figsize=(11.5, 4.8), sharex=True)

    _draw_layout_row(
        axes[0],
        packed_layout,
        preserve_rests=False,
        xmax_m=xmax_m,
    )
    _draw_layout_row(
        axes[1],
        preserved_layout,
        preserve_rests=True,
        xmax_m=xmax_m,
    )
    axes[0].set_ylabel(
        f"Packed\n(default)\n{packed_layout.total_length_m:.2f} m",
        rotation=0,
        labelpad=48,
        va="center",
        color=INK,
    )
    axes[1].set_ylabel(
        f"Rests\npreserved\n{preserved_layout.total_length_m:.2f} m",
        rotation=0,
        labelpad=48,
        va="center",
        color=INK,
    )
    axes[1].set_xlabel("Chainage (m)")
    axes[1].set_xticks(np.arange(0, xmax_m + 0.1, 5))

    speed_kmh = m_s_to_kmh(preserved_layout.speed_m_s)
    fig.suptitle("Packed melody vs. preserved rests", x=0.06, ha="left", y=0.975)
    fig.text(
        0.5,
        0.915,
        f"G4-A4-B4-C5 · 0.50 s notes · 0.10 s gaps · {speed_kmh:.0f} km/h · "
        f"{DEFAULT_GROOVE_WIDTH_M * 1000:.0f} mm width · "
        f"{DEFAULT_GROOVE_DEPTH_M * 1000:.0f} mm depth",
        ha="center",
        va="center",
        color=SLATE,
        fontsize=8.5,
    )
    _add_safety_footer(fig)
    fig.tight_layout(rect=(0.12, 0.09, 0.99, 0.885), h_pad=0.9)
    _finish_figure(fig, "packed_vs_rests")
    return packed_layout.total_length_m, preserved_layout.total_length_m


def _make_speed_drift_sensitivity() -> None:
    params = _design_parameters()
    design_speed_m_s = params.speed_max_m_s
    design_speed_kmh = m_s_to_kmh(design_speed_m_s)
    midi_note = 72
    design_frequency_hz = midi_to_hz(midi_note)
    spacing_m = frequency_to_spacing(
        frequency_hz=design_frequency_hz,
        speed_m_s=design_speed_m_s,
        groove_width_m=DEFAULT_GROOVE_WIDTH_M,
        calibration_factor=DEFAULT_CALIBRATION_FACTOR,
    )
    design_repetition_m = repetition_distance_m(spacing_m, DEFAULT_GROOVE_WIDTH_M)
    speed_values_m_s = np.linspace(design_speed_m_s * 0.8, design_speed_m_s * 1.2, 161)
    frequency_values_hz = np.asarray(
        [
            spacing_to_frequency(
                spacing_m=spacing_m,
                groove_width_m=DEFAULT_GROOVE_WIDTH_M,
                speed_m_s=float(speed_m_s),
                calibration_factor=DEFAULT_CALIBRATION_FACTOR,
            )
            for speed_m_s in speed_values_m_s
        ]
    )
    tempo_ratio = frequency_values_hz / design_frequency_hz
    cents_shift = 1200.0 * np.log2(tempo_ratio)
    speed_values_kmh = np.asarray([m_s_to_kmh(float(speed)) for speed in speed_values_m_s])

    fig, ax = plt.subplots(figsize=(10.5, 5.8))
    ratio_ax = ax.twinx()
    ax.axvspan(
        design_speed_kmh,
        speed_values_kmh[-1],
        color="#fff7ed",
        alpha=0.85,
        zorder=0,
    )
    cents_line = ax.plot(
        speed_values_kmh,
        cents_shift,
        color=BLUE,
        linewidth=2.3,
        label="Frequency shift (cents)",
        zorder=3,
    )[0]
    ratio_line = ratio_ax.plot(
        speed_values_kmh,
        tempo_ratio,
        color=AMBER,
        linewidth=1.8,
        linestyle="--",
        label="Effective tempo ratio",
        zorder=3,
    )[0]
    ax.axvline(design_speed_kmh, color="#94a3b8", linewidth=1.0, linestyle=":")
    ratio_ax.axhline(1.0, color="#cbd5e1", linewidth=0.8, linestyle=":")
    ax.set_xlim(speed_values_kmh[0], speed_values_kmh[-1])
    ax.set_xticks(np.arange(48, 73, 4))
    ax.set_xlabel("Actual vehicle speed (km/h)")
    ax.set_ylabel("Predicted frequency shift from design (cents)", color=BLUE)
    ratio_ax.set_ylabel("Effective tempo ratio (x design)", color=AMBER)
    ax.tick_params(axis="y", colors=BLUE)
    ratio_ax.tick_params(axis="y", colors=AMBER)
    ax.grid(color=GRID, linewidth=0.55)
    ax.set_axisbelow(True)
    ax.set_title("Speed-drift sensitivity at fixed groove geometry", loc="left", pad=12)

    lower_ratio = float(tempo_ratio[0])
    upper_ratio = float(tempo_ratio[-1])
    ax.annotate(
        f"{speed_values_kmh[0]:.0f} km/h · {cents_shift[0]:+.0f} cents · tempo {lower_ratio:.2f}x",
        xy=(speed_values_kmh[0], cents_shift[0]),
        xytext=(10, 14),
        textcoords="offset points",
        ha="left",
        va="bottom",
        fontsize=8,
        color=BLUE,
        bbox={"boxstyle": "round,pad=0.25", "facecolor": WHITE, "edgecolor": GRID},
    )
    ax.annotate(
        f"{speed_values_kmh[-1]:.0f} km/h · {cents_shift[-1]:+.0f} cents · "
        f"tempo {upper_ratio:.2f}x",
        xy=(speed_values_kmh[-1], cents_shift[-1]),
        xytext=(-10, -34),
        textcoords="offset points",
        ha="right",
        va="top",
        fontsize=8,
        color=BLUE,
        bbox={"boxstyle": "round,pad=0.25", "facecolor": WHITE, "edgecolor": GRID},
    )
    ax.text(
        0.99,
        0.96,
        f"Design: C5 · {design_frequency_hz:.2f} Hz · "
        f"{design_speed_kmh:.0f} km/h · {design_repetition_m * 1000:.2f} mm pitch",
        transform=ax.transAxes,
        ha="right",
        va="top",
        fontsize=8,
        color=SLATE,
        bbox={"boxstyle": "round,pad=0.35", "facecolor": WHITE, "edgecolor": GRID},
    )
    ax.text(
        0.985,
        0.10,
        "Above 60 km/h is outside HC01.",
        transform=ax.transAxes,
        ha="right",
        va="bottom",
        fontsize=8,
        color=AMBER,
    )
    ax.legend(
        handles=[cents_line, ratio_line],
        loc="upper left",
        frameon=True,
        framealpha=0.96,
        edgecolor=GRID,
        fontsize=8,
    )
    fig.text(
        0.5,
        0.943,
        "Fixed geometry from the C5 design at 60 km/h; f ∝ v, "
        "so frequency ratio also sets the playback tempo ratio",
        ha="center",
        va="center",
        color=SLATE,
        fontsize=8.5,
    )
    _add_safety_footer(fig)
    fig.tight_layout(rect=(0.02, 0.065, 0.98, 0.925))
    _finish_figure(fig, "speed_drift_sensitivity")


def main() -> None:
    _configure_matplotlib()
    _make_feasibility_envelope()
    packed_length_m, preserved_length_m = _make_packed_vs_rests()
    _make_speed_drift_sensitivity()
    print(f"Packed sample layout: {packed_length_m:.9f} m")
    print(f"Rest-preserved sample layout: {preserved_length_m:.9f} m")
    print(f"Generated deterministic SVG and {DPI}-DPI PNG figures in {Path(__file__).parent}")


if __name__ == "__main__":
    main()
