from __future__ import annotations

import json
import warnings
from pathlib import Path

import pytest

from audio_musical_road.melody.ingest import (
    read_melody,
    read_melody_csv,
    read_melody_json,
    write_melody_json,
)
from audio_musical_road.melody.schemas import Melody


def test_read_csv_reference_returns_10_events() -> None:
    """Test reading the reference melody CSV returns 10 events."""
    path = Path("examples/reference_melody.csv")
    melody = read_melody_csv(path)
    assert len(melody.events) == 10
    assert melody.source == "manual"
    assert melody.schema_version == "1.0"
    assert melody.melody_id == "reference_melody"


def test_read_csv_generates_ids_when_missing() -> None:
    """Test that missing IDs are auto-generated as manual_XXXX."""
    import csv
    import tempfile

    with tempfile.NamedTemporaryFile(mode="w", suffix=".csv", delete=False, newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["start_s", "duration_s", "pitch_hz"])
        writer.writerow(["0.0", "0.5", "440.0"])
        writer.writerow(["0.5", "0.5", "493.88"])
        temp_path = Path(f.name)

    try:
        melody = read_melody_csv(temp_path)
        assert len(melody.events) == 2
        assert melody.events[0].id == "manual_0001"
        assert melody.events[1].id == "manual_0002"
    finally:
        temp_path.unlink()


def test_read_csv_names_offending_row_and_column() -> None:
    """Test that malformed rows include row and column in error message."""
    import csv
    import tempfile

    with tempfile.NamedTemporaryFile(mode="w", suffix=".csv", delete=False, newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["start_s", "duration_s", "pitch_hz"])
        writer.writerow(["0.0", "not_a_number", "440.0"])
        temp_path = Path(f.name)

    try:
        with pytest.raises(ValueError) as exc_info:
            read_melody_csv(temp_path)
        error_msg = str(exc_info.value)
        assert "row 1" in error_msg
        assert "duration_s" in error_msg
        assert "not a valid number" in error_msg
    finally:
        temp_path.unlink()


def test_read_csv_warns_on_short_notes() -> None:
    """Test that notes with duration < 0.1s produce a warning."""
    import csv
    import tempfile

    with tempfile.NamedTemporaryFile(mode="w", suffix=".csv", delete=False, newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["start_s", "duration_s", "pitch_hz"])
        writer.writerow(["0.0", "0.05", "440.0"])  # 50ms < 100ms
        temp_path = Path(f.name)

    try:
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            read_melody_csv(temp_path)
            assert len(w) == 1
            assert "0.050 s < 0.1 s" in str(w[0].message)
    finally:
        temp_path.unlink()


def test_read_json_round_trip_byte_stable() -> None:
    """Test write -> read -> write produces byte-identical JSON."""
    import tempfile

    # Read reference melody
    melody = read_melody_csv(Path("examples/reference_melody.csv"))

    with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f1:
        temp_path1 = Path(f1.name)
    with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f2:
        temp_path2 = Path(f2.name)

    try:
        # First write
        write_melody_json(melody, temp_path1)

        # Read back
        melody2 = read_melody_json(temp_path1)

        # Second write
        write_melody_json(melody2, temp_path2)

        # Compare bytes
        content1 = temp_path1.read_bytes()
        content2 = temp_path2.read_bytes()
        assert content1 == content2, "JSON round-trip not byte-stable"
    finally:
        temp_path1.unlink(missing_ok=True)
        temp_path2.unlink(missing_ok=True)


def test_read_json_rejects_unknown_schema_version() -> None:
    """Test that unknown schema_version is rejected."""
    import tempfile

    data = {
        "schema_version": "2.0",
        "melody_id": "test",
        "source": "manual",
        "events": [
            {
                "id": "note_1",
                "source": "manual",
                "pitch_hz": 440.0,
                "midi_note": 69,
                "start_time_s": 0.0,
                "duration_s": 1.0,
                "confidence": 1.0,
                "voicing_flag": True,
                "edited_by_user": True,
            }
        ],
        "preprocessing_log": [],
    }

    with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
        json.dump(data, f)
        temp_path = Path(f.name)

    try:
        with pytest.raises(ValueError) as exc_info:
            read_melody_json(temp_path)
        assert "schema_version" in str(exc_info.value).lower() or "1.0" in str(exc_info.value)
    finally:
        temp_path.unlink()


def test_read_json_rejects_extra_keys() -> None:
    """Test that extra top-level keys are rejected."""
    import tempfile

    data = {
        "schema_version": "1.0",
        "melody_id": "test",
        "source": "manual",
        "unknown_key": "should_fail",
        "events": [
            {
                "id": "note_1",
                "source": "manual",
                "pitch_hz": 440.0,
                "midi_note": 69,
                "start_time_s": 0.0,
                "duration_s": 1.0,
                "confidence": 1.0,
                "voicing_flag": True,
                "edited_by_user": True,
            }
        ],
        "preprocessing_log": [],
    }

    with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
        json.dump(data, f)
        temp_path = Path(f.name)

    try:
        with pytest.raises(ValueError) as exc_info:
            read_melody_json(temp_path)
        assert "unknown_key" in str(exc_info.value) or "extra" in str(exc_info.value).lower()
    finally:
        temp_path.unlink()


def test_read_melody_auto_detects_suffix() -> None:
    """Test that read_melody auto-detects .csv and .json by suffix."""
    # Test CSV
    melody_csv = read_melody(Path("examples/reference_melody.csv"))
    assert isinstance(melody_csv, Melody)
    assert len(melody_csv.events) == 10

    # Test JSON (write then read)
    import tempfile

    with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
        temp_path = Path(f.name)

    try:
        write_melody_json(melody_csv, temp_path)
        melody_json = read_melody(temp_path)
        assert isinstance(melody_json, Melody)
        assert len(melody_json.events) == 10
    finally:
        temp_path.unlink()


def test_read_csv_missing_required_columns() -> None:
    """Test that missing required columns raise descriptive error."""
    import csv
    import tempfile

    with tempfile.NamedTemporaryFile(mode="w", suffix=".csv", delete=False, newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["pitch_hz", "start_s"])  # Missing duration_s
        writer.writerow(["440.0", "0.0"])
        temp_path = Path(f.name)

    try:
        with pytest.raises(ValueError) as exc_info:
            read_melody_csv(temp_path)
        assert "duration_s" in str(exc_info.value)
    finally:
        temp_path.unlink()


def test_read_csv_infers_pitch_from_midi() -> None:
    """Test that pitch_hz is inferred from midi_note when missing."""
    import csv
    import tempfile

    with tempfile.NamedTemporaryFile(mode="w", suffix=".csv", delete=False, newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["start_s", "duration_s", "midi_note"])
        writer.writerow(["0.0", "0.5", "69"])  # A4 = 440 Hz
        temp_path = Path(f.name)

    try:
        melody = read_melody_csv(temp_path)
        assert len(melody.events) == 1
        assert melody.events[0].pitch_hz == pytest.approx(440.0, rel=1e-6)
        assert melody.events[0].midi_note == 69
    finally:
        temp_path.unlink()


def test_read_csv_rejects_invalid_source() -> None:
    """Test that invalid source value is rejected."""
    import csv
    import tempfile

    with tempfile.NamedTemporaryFile(mode="w", suffix=".csv", delete=False, newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["start_s", "duration_s", "pitch_hz", "source"])
        writer.writerow(["0.0", "0.5", "440.0", "invalid_source"])
        temp_path = Path(f.name)

    try:
        with pytest.raises(ValueError) as exc_info:
            read_melody_csv(temp_path)
        assert "invalid_source" in str(exc_info.value)
    finally:
        temp_path.unlink()


def test_write_melody_json_deterministic_keys() -> None:
    """Test that write_melody_json produces deterministic key order."""
    import tempfile

    melody = read_melody_csv(Path("examples/reference_melody.csv"))

    with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f1:
        temp_path1 = Path(f1.name)
    with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f2:
        temp_path2 = Path(f2.name)

    try:
        write_melody_json(melody, temp_path1)
        write_melody_json(melody, temp_path2)

        content1 = temp_path1.read_bytes()
        content2 = temp_path2.read_bytes()
        assert content1 == content2
    finally:
        temp_path1.unlink(missing_ok=True)
        temp_path2.unlink(missing_ok=True)


def test_read_csv_confidence_required_for_transcribed() -> None:
    """Test that confidence is required for transcribed source."""
    import csv
    import tempfile

    with tempfile.NamedTemporaryFile(mode="w", suffix=".csv", delete=False, newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["start_s", "duration_s", "pitch_hz", "source"])
        writer.writerow(["0.0", "0.5", "440.0", "transcribed"])
        temp_path = Path(f.name)

    try:
        with pytest.raises(ValueError) as exc_info:
            read_melody_csv(temp_path)
        assert "confidence" in str(exc_info.value).lower()
    finally:
        temp_path.unlink()
