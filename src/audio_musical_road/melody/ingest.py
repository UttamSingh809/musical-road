from __future__ import annotations

import csv
import json
import math
import warnings
from pathlib import Path

from audio_musical_road.melody.schemas import Melody, MusicalEvent

REQUIRED_CSV_COLUMNS = ["start_s", "duration_s"]
OPTIONAL_CSV_COLUMNS = [
    "id",
    "midi_note",
    "pitch_hz",
    "source",
    "confidence",
    "voicing_flag",
    "edited_by_user",
]


def _parse_float(value: str, row_num: int, col: str) -> float:
    try:
        return float(value)
    except ValueError:
        raise ValueError(
            f"row {row_num}, column '{col}': '{value}' is not a valid number — "
            f"provide a valid float"
        ) from None


def _parse_int(value: str, row_num: int, col: str) -> int:
    try:
        return int(value)
    except ValueError:
        raise ValueError(
            f"row {row_num}, column '{col}': '{value}' is not a valid integer — "
            f"provide a valid integer"
        ) from None


def _parse_bool(value: str, row_num: int, col: str) -> bool:
    v = value.strip().lower()
    if v in ("true", "1", "yes", "y"):
        return True
    if v in ("false", "0", "no", "n"):
        return False
    raise ValueError(
        f"row {row_num}, column '{col}': '{value}' is not a valid boolean — "
        f"use true/false, 1/0, yes/no"
    )


def read_melody_csv(path: Path) -> Melody:
    """Read a melody from a CSV file.

    CSV schema (header required, column order flexible):
      id, midi_note, pitch_hz, start_s, duration_s,
      source, confidence, voicing_flag, edited_by_user

    Args:
        path: Path to the CSV file.

    Returns:
        A Melody with source="manual" and empty preprocessing_log.

    Raises:
        ValueError: If any row is malformed, naming row and column.
    """
    events: list[MusicalEvent] = []

    with path.open("r", newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames is None:
            raise ValueError("CSV file is empty or missing header")

        fieldnames = [fn.strip() for fn in reader.fieldnames]

        # Check required columns
        for req in REQUIRED_CSV_COLUMNS:
            if req not in fieldnames:
                raise ValueError(
                    f"Missing required column '{req}' — CSV must have header "
                    f"with {REQUIRED_CSV_COLUMNS}"
                )

        for row_idx, row in enumerate(reader, start=1):
            # Strip whitespace from all values
            row = {k: v.strip() if isinstance(v, str) else v for k, v in row.items()}

            # id: generate if missing
            event_id = row.get("id", "").strip()
            if not event_id:
                event_id = f"manual_{row_idx:04d}"

            # midi_note: None if empty
            midi_note = None
            if "midi_note" in row and row["midi_note"].strip():
                midi_note = _parse_int(row["midi_note"], row_idx, "midi_note")
                if not (0 <= midi_note <= 127):
                    raise ValueError(
                        f"row {row_idx}, column 'midi_note': {midi_note} not in 0..127 — "
                        f"provide a valid MIDI note number"
                    )

            # pitch_hz: required (or infer from midi_note if provided)
            pitch_hz = 0.0
            if "pitch_hz" in row and row["pitch_hz"].strip():
                pitch_hz = _parse_float(row["pitch_hz"], row_idx, "pitch_hz")
                if pitch_hz <= 0 or not math.isfinite(pitch_hz):
                    raise ValueError(
                        f"row {row_idx}, column 'pitch_hz': {pitch_hz} must be "
                        f"positive and finite — provide a valid frequency in Hz"
                    )
            elif midi_note is not None:
                from audio_musical_road.melody.pitch import midi_to_hz

                pitch_hz = midi_to_hz(midi_note)
            else:
                raise ValueError(
                    f"row {row_idx}, column 'pitch_hz': missing and no midi_note provided — "
                    f"provide either pitch_hz or midi_note"
                )

            # start_s: required
            start_s = _parse_float(row["start_s"], row_idx, "start_s")
            if start_s < 0 or not math.isfinite(start_s):
                raise ValueError(
                    f"row {row_idx}, column 'start_s': {start_s} must be >= 0 and finite — "
                    f"provide a valid start time in seconds"
                )

            # duration_s: required
            duration_s = _parse_float(row["duration_s"], row_idx, "duration_s")
            if duration_s <= 0 or not math.isfinite(duration_s):
                raise ValueError(
                    f"row {row_idx}, column 'duration_s': {duration_s} must be > 0 and finite — "
                    f"provide a valid duration in seconds"
                )

            # Warn on short notes (< 0.1 s)
            if duration_s < 0.1:
                warnings.warn(
                    f"row {row_idx}: note duration {duration_s:.3f} s < 0.1 s — "
                    f"may produce zero grooves at typical speeds",
                    UserWarning,
                    stacklevel=2,
                )

            # source: default "manual" for CSV
            source = row.get("source", "manual").strip() or "manual"
            if source not in ("manual", "transcribed", "imported"):
                raise ValueError(
                    f"row {row_idx}, column 'source': '{source}' invalid — "
                    f"must be one of: manual, transcribed, imported"
                )

            # confidence: default 1.0 for manual
            confidence = 1.0
            if "confidence" in row and row["confidence"].strip():
                confidence = _parse_float(row["confidence"], row_idx, "confidence")
                if not (0 <= confidence <= 1):
                    raise ValueError(
                        f"row {row_idx}, column 'confidence': {confidence} not in [0, 1] — "
                        f"provide a value between 0 and 1"
                    )
            elif source != "manual":
                raise ValueError(
                    f"row {row_idx}, column 'confidence': required for non-manual source — "
                    f"provide a confidence value in [0, 1]"
                )

            # voicing_flag: default True
            voicing_flag = True
            if "voicing_flag" in row and row["voicing_flag"].strip():
                voicing_flag = _parse_bool(row["voicing_flag"], row_idx, "voicing_flag")

            # edited_by_user: default True for manual
            edited_by_user = True
            if "edited_by_user" in row and row["edited_by_user"].strip():
                edited_by_user = _parse_bool(row["edited_by_user"], row_idx, "edited_by_user")
            elif source != "manual":
                edited_by_user = False

            event = MusicalEvent(
                id=event_id,
                source=source,  # type: ignore[arg-type]
                pitch_hz=pitch_hz,
                midi_note=midi_note,
                start_time_s=start_s,
                duration_s=duration_s,
                confidence=confidence,
                voicing_flag=voicing_flag,
                edited_by_user=edited_by_user,
            )
            events.append(event)

    if not events:
        raise ValueError("CSV contains no valid events — at least one event required")

    return Melody(
        schema_version="1.0",
        melody_id=path.stem,
        source="manual",
        events=events,
        preprocessing_log=[],
    )


def read_melody_json(path: Path) -> Melody:
    """Read a melody from a JSON file (strict schema validation).

    Args:
        path: Path to the JSON file.

    Returns:
        A Melody instance.

    Raises:
        ValueError: If schema_version is not "1.0" or unknown keys present.
    """
    with path.open("r", encoding="utf-8") as f:
        data = json.load(f)

    # Pydantic will handle validation including extra="forbid"
    return Melody.model_validate(data)


def write_melody_json(melody: Melody, path: Path) -> None:
    """Write a melody to a JSON file with deterministic output.

    Keys are sorted, 2-space indent, events in original order, UTF-8,
    newline at EOF.

    Args:
        melody: The Melody to write.
        path: Output path.
    """
    # Use model_dump with mode='json' to get JSON-serializable dict
    data = melody.model_dump(mode="json")

    # Ensure deterministic key order: sort top-level keys
    # but keep events in original order
    ordered_data = {
        "schema_version": data["schema_version"],
        "melody_id": data["melody_id"],
        "source": data["source"],
        "events": data["events"],
        "preprocessing_log": data["preprocessing_log"],
    }

    with path.open("w", encoding="utf-8") as f:
        json.dump(ordered_data, f, indent=2, ensure_ascii=False, sort_keys=False)
        f.write("\n")  # newline at EOF


def read_melody(path: Path) -> Melody:
    """Auto-detect format by suffix and read melody.

    Args:
        path: Path to melody file (.csv or .json).

    Returns:
        A Melody instance.

    Raises:
        ValueError: If suffix is not .csv or .json.
    """
    suffix = path.suffix.lower()
    if suffix == ".csv":
        return read_melody_csv(path)
    elif suffix == ".json":
        return read_melody_json(path)
    else:
        raise ValueError(f"Unsupported file format: {suffix} — use .csv or .json")
