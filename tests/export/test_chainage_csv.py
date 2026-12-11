from __future__ import annotations

import hashlib
import tempfile
from pathlib import Path

import pytest

from audio_musical_road.constraints.checker import check_layout
from audio_musical_road.constraints.rules import DesignParameters
from audio_musical_road.export.chainage_csv import CHAINAGE_HEADER, write_chainage_csv
from audio_musical_road.geometry.layout import compile_layout
from audio_musical_road.melody.ingest import read_melody_csv
from audio_musical_road.physics.calibration import DEFAULT_CALIBRATION_FACTOR
from audio_musical_road.physics.units import (
    DEFAULT_GROOVE_DEPTH_M,
    DEFAULT_GROOVE_WIDTH_M,
    REFERENCE_SPEED_M_S,
    kmh_to_m_s,
    mm_to_m,
)


def test_header_is_exact() -> None:
    """Test that CHAINAGE_HEADER matches expected format."""
    expected = (
        "segment_id,event_id,chainage_m,groove_index,"
        "repetition_distance_m,groove_width_m,depth_m,"
        "predicted_frequency_hz"
    )
    assert expected == CHAINAGE_HEADER


def test_row_count_equals_total_grooves() -> None:
    """Test that CSV row count equals total grooves in layout."""
    melody = read_melody_csv(Path("examples/reference_melody.csv"))
    layout = compile_layout(
        melody=melody,
        speed_m_s=REFERENCE_SPEED_M_S,
        groove_width_m=DEFAULT_GROOVE_WIDTH_M,
        depth_m=DEFAULT_GROOVE_DEPTH_M,
        calibration_factor=DEFAULT_CALIBRATION_FACTOR,
    )

    with tempfile.NamedTemporaryFile(suffix=".csv", delete=False) as f:
        temp_path = Path(f.name)

    try:
        _ = write_chainage_csv(layout, temp_path, overwrite=True)
        content = temp_path.read_text(encoding="utf-8")
        lines = content.strip().split("\n")
        # Header + data rows
        total_grooves = sum(len(s.grooves) for s in layout.segments)
        assert len(lines) == total_grooves + 1  # +1 for header
    finally:
        temp_path.unlink(missing_ok=True)


def test_float_format_is_six_places() -> None:
    """Test that all float values are formatted to 6 decimal places."""
    melody = read_melody_csv(Path("examples/reference_melody.csv"))
    layout = compile_layout(
        melody=melody,
        speed_m_s=REFERENCE_SPEED_M_S,
        groove_width_m=DEFAULT_GROOVE_WIDTH_M,
        depth_m=DEFAULT_GROOVE_DEPTH_M,
        calibration_factor=DEFAULT_CALIBRATION_FACTOR,
    )

    with tempfile.NamedTemporaryFile(suffix=".csv", delete=False) as f:
        temp_path = Path(f.name)

    try:
        write_chainage_csv(layout, temp_path, overwrite=True)
        content = temp_path.read_text(encoding="utf-8")
        lines = content.strip().split("\n")
        for line in lines[1:]:  # Skip header
            parts = line.split(",")
            # 0: segment_id (str), 1: event_id (str), 2: chainage_m (float),
            # 3: groove_index (int), 4: repetition_distance_m (float),
            # 5: groove_width_m (float), 6: depth_m (float), 7: predicted_frequency_hz (float)
            for i, part in enumerate(parts):
                if i in (0, 1):  # segment_id, event_id are strings
                    continue
                if i == 3:  # groove_index is integer
                    assert part.isdigit()
                else:
                    # Float columns should have exactly 6 decimal places
                    if "." in part:
                        decimal_places = len(part.split(".")[1])
                        assert decimal_places == 6, (
                            f"Column {i} has {decimal_places} decimal places: {part}"
                        )
    finally:
        temp_path.unlink(missing_ok=True)


def test_no_trailing_whitespace_on_any_line() -> None:
    """Test that no line has trailing whitespace."""
    melody = read_melody_csv(Path("examples/reference_melody.csv"))
    layout = compile_layout(
        melody=melody,
        speed_m_s=REFERENCE_SPEED_M_S,
        groove_width_m=DEFAULT_GROOVE_WIDTH_M,
        depth_m=DEFAULT_GROOVE_DEPTH_M,
        calibration_factor=DEFAULT_CALIBRATION_FACTOR,
    )

    with tempfile.NamedTemporaryFile(suffix=".csv", delete=False) as f:
        temp_path = Path(f.name)

    try:
        write_chainage_csv(layout, temp_path, overwrite=True)
        content = temp_path.read_text(encoding="utf-8")
        for line in content.splitlines():
            assert line == line.rstrip(), f"Trailing whitespace found: {line!r}"
    finally:
        temp_path.unlink(missing_ok=True)


def test_refuses_to_overwrite_without_force() -> None:
    """Test that write_chainage_csv refuses to overwrite existing file without force=True."""
    melody = read_melody_csv(Path("examples/reference_melody.csv"))
    layout = compile_layout(
        melody=melody,
        speed_m_s=REFERENCE_SPEED_M_S,
        groove_width_m=DEFAULT_GROOVE_WIDTH_M,
        depth_m=DEFAULT_GROOVE_DEPTH_M,
        calibration_factor=DEFAULT_CALIBRATION_FACTOR,
    )

    with tempfile.NamedTemporaryFile(suffix=".csv", delete=False) as f:
        temp_path = Path(f.name)

    try:
        write_chainage_csv(layout, temp_path, overwrite=True)
        with pytest.raises(FileExistsError):
            write_chainage_csv(layout, temp_path, overwrite=False)
    finally:
        temp_path.unlink(missing_ok=True)


def test_overwrites_when_force_true() -> None:
    """Test that write_chainage_csv overwrites when force=True."""
    melody = read_melody_csv(Path("examples/reference_melody.csv"))
    layout = compile_layout(
        melody=melody,
        speed_m_s=REFERENCE_SPEED_M_S,
        groove_width_m=DEFAULT_GROOVE_WIDTH_M,
        depth_m=DEFAULT_GROOVE_DEPTH_M,
        calibration_factor=DEFAULT_CALIBRATION_FACTOR,
    )

    with tempfile.NamedTemporaryFile(suffix=".csv", delete=False) as f:
        temp_path = Path(f.name)

    try:
        write_chainage_csv(layout, temp_path, overwrite=True)
        write_chainage_csv(layout, temp_path, overwrite=True)  # Should not raise
        content = temp_path.read_text(encoding="utf-8")
        assert content.count("\n") > 1  # Has data
    finally:
        temp_path.unlink(missing_ok=True)


def test_sha256_is_stable_across_runs() -> None:
    """Test that SHA-256 is stable across runs."""
    melody = read_melody_csv(Path("examples/reference_melody.csv"))
    layout = compile_layout(
        melody=melody,
        speed_m_s=REFERENCE_SPEED_M_S,
        groove_width_m=DEFAULT_GROOVE_WIDTH_M,
        depth_m=DEFAULT_GROOVE_DEPTH_M,
        calibration_factor=DEFAULT_CALIBRATION_FACTOR,
    )

    with tempfile.NamedTemporaryFile(suffix=".csv", delete=False) as f1:
        temp_path1 = Path(f1.name)
    with tempfile.NamedTemporaryFile(suffix=".csv", delete=False) as f2:
        temp_path2 = Path(f2.name)

    try:
        hash1 = write_chainage_csv(layout, temp_path1, overwrite=True)
        hash2 = write_chainage_csv(layout, temp_path2, overwrite=True)
        assert hash1 == hash2
        # Verify hash matches file content
        content1 = temp_path1.read_bytes()
        content2 = temp_path2.read_bytes()
        assert hashlib.sha256(content1).hexdigest() == hash1
        assert hashlib.sha256(content2).hexdigest() == hash2
    finally:
        temp_path1.unlink(missing_ok=True)
        temp_path2.unlink(missing_ok=True)


def test_chainage_writer_deterministic_for_50kmh_reference() -> None:
    """Verifies the chainage CSV writer produces deterministic output for the
    reference melody at 50 km/h.

    Note: at 50 km/h the reference melody is infeasible under the
    `repetition_distance_min` hard constraint (segments ref_07 and ref_08).
    This test exercises the writer, not acceptance;
    `test_golden_hash_reference_melody_at_60kmh` is the canonical acceptance test.
    """
    melody = read_melody_csv(Path("examples/reference_melody.csv"))
    layout = compile_layout(
        melody=melody,
        speed_m_s=REFERENCE_SPEED_M_S,
        groove_width_m=DEFAULT_GROOVE_WIDTH_M,
        depth_m=DEFAULT_GROOVE_DEPTH_M,
        calibration_factor=DEFAULT_CALIBRATION_FACTOR,
    )

    with tempfile.NamedTemporaryFile(suffix=".csv", delete=False) as f:
        temp_path = Path(f.name)

    try:
        hash_val = write_chainage_csv(layout, temp_path, overwrite=True)

        golden_path = Path("tests/fixtures/chainage_writer_50kmh.sha256")
        golden_hash = golden_path.read_text(encoding="utf-8").strip()
        assert hash_val == golden_hash, f"Hash mismatch: {hash_val} != {golden_hash}"
    finally:
        temp_path.unlink(missing_ok=True)


def test_golden_hash_reference_melody_at_60kmh() -> None:
    """Canonical acceptance for the reference melody at 60 km/h."""
    melody = read_melody_csv(Path("examples/reference_melody.csv"))
    speed_m_s = kmh_to_m_s(60)
    groove_width_m = mm_to_m(24)
    groove_depth_m = mm_to_m(4)
    layout = compile_layout(
        melody=melody,
        speed_m_s=speed_m_s,
        groove_width_m=groove_width_m,
        depth_m=groove_depth_m,
        calibration_factor=DEFAULT_CALIBRATION_FACTOR,
    )
    params = DesignParameters(
        target_speed_m_s=speed_m_s,
        groove_width_m=groove_width_m,
        groove_depth_m=groove_depth_m,
        road_length_budget_m=None,
    )
    report = check_layout(layout, params, melody)
    assert report.hard_failures == ()

    with tempfile.TemporaryDirectory() as tmp_dir:
        chainage_path = Path(tmp_dir) / "chainage.csv"
        writer_hash = write_chainage_csv(layout, chainage_path)
        actual_hash = hashlib.sha256(chainage_path.read_bytes()).hexdigest()
        expected_hash = (
            Path("tests/fixtures/reference_chainage.sha256").read_text(encoding="utf-8").strip()
        )

    assert actual_hash == writer_hash
    assert actual_hash == expected_hash
