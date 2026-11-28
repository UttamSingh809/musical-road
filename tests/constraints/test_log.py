from __future__ import annotations

import json

import pytest

from audio_musical_road.constraints.log import TransformationEntry, TransformationLog


def test_transformation_entry_is_frozen() -> None:
    """Test that TransformationEntry is frozen (immutable)."""
    from dataclasses import FrozenInstanceError

    entry = TransformationEntry(
        transform_type="octave_shift",
        event_id="note_01",
        parameter="midi_note",
        original_value=72,
        new_value=60,
        reason="Shift down to fit frequency range",
        rule_triggered="repetition_distance_min",
    )

    with pytest.raises(FrozenInstanceError):
        entry.transform_type = "modified"


def test_log_applied_true_when_entries_present() -> None:
    """Test that TransformationLog.applied is True when entries exist."""
    entry = TransformationEntry(
        transform_type="octave_shift",
        event_id="note_01",
        parameter="midi_note",
        original_value=72,
        new_value=60,
        reason="Shift down to fit frequency range",
        rule_triggered="repetition_distance_min",
    )
    log = TransformationLog(
        entries=(entry,),
        initial_hard_failures=2,
        final_hard_failures=0,
    )
    assert log.applied is True


def test_log_applied_false_when_empty() -> None:
    """Test that TransformationLog.applied is False when empty."""
    log = TransformationLog(
        entries=(),
        initial_hard_failures=0,
        final_hard_failures=0,
    )
    assert log.applied is False


def test_log_to_dict_is_json_serializable() -> None:
    """Test that TransformationLog.to_dict() produces JSON-serializable output."""
    entry = TransformationEntry(
        transform_type="octave_shift",
        event_id="note_01",
        parameter="midi_note",
        original_value=72,
        new_value=60,
        reason="Shift down to fit frequency range",
        rule_triggered="repetition_distance_min",
    )
    log = TransformationLog(
        entries=(entry,),
        initial_hard_failures=2,
        final_hard_failures=0,
    )

    # This must not raise
    json_str = json.dumps(log.to_dict())
    assert isinstance(json_str, str)

    # Verify we can parse it back
    parsed = json.loads(json_str)
    assert "entries" in parsed
    assert len(parsed["entries"]) == 1
    assert parsed["entries"][0]["transform_type"] == "octave_shift"


def test_log_to_dict_preserves_entries() -> None:
    """Test that to_dict preserves all entry fields."""
    entry = TransformationEntry(
        transform_type="duration_scale",
        event_id="note_02",
        parameter="duration_s",
        original_value=1.0,
        new_value=0.5,
        reason="Compress duration to fit budget",
        rule_triggered="road_length_budget",
    )
    log = TransformationLog(
        entries=(entry,),
        initial_hard_failures=1,
        final_hard_failures=0,
    )

    d = log.to_dict()
    assert d["initial_hard_failures"] == 1
    assert d["final_hard_failures"] == 0
    assert len(d["entries"]) == 1
    e = d["entries"][0]
    assert e["transform_type"] == "duration_scale"
    assert e["event_id"] == "note_02"
    assert e["parameter"] == "duration_s"
    assert e["original_value"] == 1.0
    assert e["new_value"] == 0.5
    assert e["reason"] == "Compress duration to fit budget"
    assert e["rule_triggered"] == "road_length_budget"


def test_log_to_dict_with_multiple_entries() -> None:
    """Test to_dict with multiple transformation entries."""
    entries = (
        TransformationEntry(
            transform_type="octave_shift",
            event_id="note_01",
            parameter="midi_note",
            original_value=72,
            new_value=60,
            reason="Shift down to fit frequency range",
            rule_triggered="repetition_distance_min",
        ),
        TransformationEntry(
            transform_type="duration_scale",
            event_id="note_02",
            parameter="duration_s",
            original_value=1.0,
            new_value=0.8,
            reason="Compress duration to fit budget",
            rule_triggered="road_length_budget",
        ),
        TransformationEntry(
            transform_type="note_drop",
            event_id="note_10",
            parameter="removed",
            original_value=None,
            new_value=None,
            reason="Drop last note to fit budget",
            rule_triggered="road_length_budget",
        ),
    )
    log = TransformationLog(
        entries=entries,
        initial_hard_failures=3,
        final_hard_failures=0,
    )

    d = log.to_dict()
    assert len(d["entries"]) == 3
    assert d["initial_hard_failures"] == 3
    assert d["final_hard_failures"] == 0
    assert d["entries"][0]["transform_type"] == "octave_shift"
    assert d["entries"][1]["transform_type"] == "duration_scale"
    assert d["entries"][2]["transform_type"] == "note_drop"


def test_transformation_entry_with_none_values() -> None:
    """Test TransformationEntry with None values for original/new."""
    entry = TransformationEntry(
        transform_type="note_drop",
        event_id="note_10",
        parameter="removed",
        original_value=None,
        new_value=None,
        reason="Drop last note to fit budget",
        rule_triggered="road_length_budget",
    )
    log = TransformationLog(
        entries=(entry,),
        initial_hard_failures=1,
        final_hard_failures=0,
    )

    d = log.to_dict()
    assert d["entries"][0]["original_value"] is None
    assert d["entries"][0]["new_value"] is None

    # Verify JSON serialization handles None
    json_str = json.dumps(d)
    assert "null" in json_str
