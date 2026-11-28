from __future__ import annotations

from audio_musical_road.geometry.grooves import Groove
from audio_musical_road.geometry.layout import Layout, Segment
from audio_musical_road.melody.schemas import MusicalEvent
from audio_musical_road.validation.benchmark import BenchmarkCase, BenchmarkComparison
from audio_musical_road.validation.fem_adapter import FEMMaterial, FEMPacket
from audio_musical_road.validation.report import (
    BENCHMARK_TEMPLATE,
    CONCLUSIONS_TEMPLATE,
    FEM_TEMPLATE,
    REPORT_TEMPLATE,
    SENSITIVITY_TEMPLATE,
    UNCERTAINTY_TEMPLATE,
    generate_report,
    save_report,
)
from audio_musical_road.validation.sensitivity import (
    AnalyticalSensitivity,
    SensitivityResult,
)
from audio_musical_road.validation.uncertainty import UncertaintyResult


class TestReportTemplates:
    def test_templates_exist(self) -> None:
        assert REPORT_TEMPLATE is not None
        assert SENSITIVITY_TEMPLATE is not None
        assert UNCERTAINTY_TEMPLATE is not None
        assert BENCHMARK_TEMPLATE is not None
        assert FEM_TEMPLATE is not None
        assert CONCLUSIONS_TEMPLATE is not None

    def test_report_template_contains_disclaimer(self) -> None:
        assert "DISCLAIMER" in REPORT_TEMPLATE
        assert "theoretical proposal" in REPORT_TEMPLATE.lower()
        assert "not a construction specification" in REPORT_TEMPLATE.lower()


class TestGenerateReport:
    def create_test_layout(self) -> Layout:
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
        return Layout(
            speed_m_s=13.889,
            groove_width_m=0.024,
            depth_m=0.004,
            calibration_factor=1.0,
            segments=tuple(segments),
            transitions=(),
            total_length_m=20.0,
        )

    def create_test_sensitivity_results(self) -> tuple[SensitivityResult, ...]:
        analytical = AnalyticalSensitivity(
            df_dv=10.0,
            df_ds=-1000.0,
            df_dw=-1000.0,
            df_dk=440.0,
            percent_df_dv=1.0,
            percent_df_ds=-0.5,
            percent_df_dw=-0.5,
            percent_df_dk=1.0,
        )
        return (
            SensitivityResult(
                sweeps=(),
                rankings=(),
                interpretations={},
                analytical=analytical,
            ),
            SensitivityResult(
                sweeps=(),
                rankings=(),
                interpretations={},
                analytical=analytical,
            ),
        )

    def create_test_uncertainty_results(self) -> tuple[UncertaintyResult, ...]:
        return (
            UncertaintyResult(
                nominal_frequency_hz=440.0,
                sigma_frequency_hz=5.0,
                relative_sigma=0.011,
                lower_hz=435.0,
                upper_hz=445.0,
                contributions={"speed": 0.3, "spacing": 0.4, "width": 0.2, "calibration": 0.1},
                assumptions=("first-order approximation", "independent inputs"),
            ),
            UncertaintyResult(
                nominal_frequency_hz=493.88,
                sigma_frequency_hz=6.0,
                relative_sigma=0.012,
                lower_hz=487.88,
                upper_hz=499.88,
                contributions={"speed": 0.3, "spacing": 0.4, "width": 0.2, "calibration": 0.1},
                assumptions=("first-order approximation", "independent inputs"),
            ),
        )

    def create_test_benchmark_results(self) -> tuple[BenchmarkComparison, ...]:
        bm = BenchmarkCase(
            name="Test_Benchmark",
            speed_m_s=13.889,
            spacing_m=0.030,
            width_m=0.024,
            calibration_factor=1.0,
            expected_frequency_hz=440.0,
            tolerance_hz=10.0,
            source="Test source",
        )
        return (
            BenchmarkComparison(
                benchmark=bm,
                predicted_frequency_hz=442.0,
                delta_hz=2.0,
                within_tolerance=True,
                notes="Test note",
            ),
        )

    def create_test_fem_packets(self) -> tuple[FEMPacket, ...]:
        mat = FEMMaterial(
            name="Test_Material",
            youngs_modulus_pa=3.0e9,
            poissons_ratio=0.35,
            density_kg_m3=2350.0,
        )
        return (
            FEMPacket(
                segment_id="seg_0001",
                chainage_start_m=0.0,
                chainage_end_m=10.0,
                groove_width_m=0.024,
                groove_depth_m=0.004,
                groove_spacing_m=0.030,
                num_grooves=5,
                material=mat,
                speed_m_s=13.889,
                calibration_factor=1.0,
                assumptions=("test assumption",),
            ),
            FEMPacket(
                segment_id="seg_0002",
                chainage_start_m=10.0,
                chainage_end_m=20.0,
                groove_width_m=0.024,
                groove_depth_m=0.004,
                groove_spacing_m=0.027,
                num_grooves=4,
                material=mat,
                speed_m_s=13.889,
                calibration_factor=1.0,
                assumptions=("test assumption",),
            ),
        )

    def test_generate_report_basic(self) -> None:
        layout = self.create_test_layout()
        report = generate_report(
            project_name="Test Project",
            layout_id="layout_001",
            layout=layout,
            sensitivity_results=self.create_test_sensitivity_results(),
            uncertainty_results=self.create_test_uncertainty_results(),
            benchmark_results=self.create_test_benchmark_results(),
            fem_packets=self.create_test_fem_packets(),
            generated_utc="2026-01-15T10:30:00Z",
        )
        assert isinstance(report, str)
        assert len(report) > 0
        assert "Test Project" in report
        assert "layout_001" in report
        assert "2026-01-15T10:30:00Z" in report

    def test_report_contains_disclaimer(self) -> None:
        layout = self.create_test_layout()
        report = generate_report(
            project_name="Test",
            layout_id="test",
            layout=layout,
            sensitivity_results=(),
            uncertainty_results=(),
            benchmark_results=(),
            fem_packets=(),
            generated_utc="2026-01-15T10:30:00Z",
        )
        assert "THEORETICAL PROPOSAL" in report
        assert "NOT A CONSTRUCTION SPECIFICATION" in report
        assert "professional civil" in report.lower()

    def test_report_contains_layout_summary(self) -> None:
        layout = self.create_test_layout()
        report = generate_report(
            project_name="Test",
            layout_id="test",
            layout=layout,
            sensitivity_results=(),
            uncertainty_results=(),
            benchmark_results=(),
            fem_packets=(),
            generated_utc="2026-01-15T10:30:00Z",
        )
        assert "Layout Summary" in report
        assert "13.889" in report  # speed_m_s
        assert "0.024" in report  # groove_width_m
        assert "0.004" in report  # depth_m
        assert "1.000" in report  # calibration_factor

    def test_report_with_sensitivity(self) -> None:
        layout = self.create_test_layout()
        report = generate_report(
            project_name="Test",
            layout_id="test",
            layout=layout,
            sensitivity_results=self.create_test_sensitivity_results(),
            uncertainty_results=(),
            benchmark_results=(),
            fem_packets=(),
            generated_utc="2026-01-15T10:30:00Z",
        )
        assert "Sensitivity Analysis" in report
        assert "df/dv" in report
        assert "df/ds" in report
        assert "df/dw" in report
        assert "df/dk" in report

    def test_report_with_uncertainty(self) -> None:
        layout = self.create_test_layout()
        report = generate_report(
            project_name="Test",
            layout_id="test",
            layout=layout,
            sensitivity_results=(),
            uncertainty_results=self.create_test_uncertainty_results(),
            benchmark_results=(),
            fem_packets=(),
            generated_utc="2026-01-15T10:30:00Z",
        )
        assert "Uncertainty Propagation" in report
        assert "Nominal" in report
        assert "sigma_f" in report
        assert "Contributions" in report
        assert "Assumptions" in report

    def test_report_with_benchmark(self) -> None:
        layout = self.create_test_layout()
        report = generate_report(
            project_name="Test",
            layout_id="test",
            layout=layout,
            sensitivity_results=(),
            uncertainty_results=(),
            benchmark_results=self.create_test_benchmark_results(),
            fem_packets=(),
            generated_utc="2026-01-15T10:30:00Z",
        )
        assert "Benchmark Comparison" in report
        assert "Within" in report
        assert "✓" in report or "✗" in report

    def test_report_with_fem(self) -> None:
        layout = self.create_test_layout()
        report = generate_report(
            project_name="Test",
            layout_id="test",
            layout=layout,
            sensitivity_results=(),
            uncertainty_results=(),
            benchmark_results=(),
            fem_packets=self.create_test_fem_packets(),
            generated_utc="2026-01-15T10:30:00Z",
        )
        assert "FEM Export Summary" in report
        assert "seg_0001" in report
        assert "seg_0002" in report
        assert "EXPORT ADAPTERS ONLY" in report

    def test_report_empty_sections(self) -> None:
        layout = self.create_test_layout()
        report = generate_report(
            project_name="Test",
            layout_id="test",
            layout=layout,
            sensitivity_results=(),
            uncertainty_results=(),
            benchmark_results=(),
            fem_packets=(),
            generated_utc="2026-01-15T10:30:00Z",
        )
        assert "No sensitivity analysis performed" in report
        assert "No uncertainty propagation performed" in report
        assert "No benchmark comparison performed" in report
        assert "No FEM packets generated" in report

    def test_report_conclusions(self) -> None:
        layout = self.create_test_layout()
        report = generate_report(
            project_name="Test",
            layout_id="test",
            layout=layout,
            sensitivity_results=self.create_test_sensitivity_results(),
            uncertainty_results=self.create_test_uncertainty_results(),
            benchmark_results=self.create_test_benchmark_results(),
            fem_packets=self.create_test_fem_packets(),
            generated_utc="2026-01-15T10:30:00Z",
        )
        assert "Conclusions" in report
        assert "Limitations" in report
        assert "Required Next Steps" in report
        assert "does not authorize construction" in report


class TestSaveReport:
    def test_save_report_creates_file(self, tmp_path) -> None:
        layout = Layout(
            speed_m_s=13.889,
            groove_width_m=0.024,
            depth_m=0.004,
            calibration_factor=1.0,
            segments=(),
            transitions=(),
            total_length_m=0.0,
        )
        report = generate_report(
            project_name="Test",
            layout_id="test",
            layout=layout,
            sensitivity_results=(),
            uncertainty_results=(),
            benchmark_results=(),
            fem_packets=(),
            generated_utc="2026-01-15T10:30:00Z",
        )
        output_file = tmp_path / "test_report.md"
        save_report(report, str(output_file))
        assert output_file.exists()
        content = output_file.read_text(encoding="utf-8")
        assert content == report
