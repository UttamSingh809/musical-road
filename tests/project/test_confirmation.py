from __future__ import annotations

import json
from pathlib import Path

import pytest

from audio_musical_road.errors import ConfirmationRequiredError, ReproducibilityError
from audio_musical_road.melody.schemas import Melody
from audio_musical_road.project.confirmation import (
    melody_hash,
    read_confirmation_pair,
    require_confirmation,
    write_confirmation_pair,
)


def _melody(
    *,
    source: str = "transcribed",
    pitch_hz: float = 440.0,
) -> Melody:
    return Melody.model_validate(
        {
            "schema_version": "1.0",
            "melody_id": f"{source}_test",
            "source": source,
            "events": [
                {
                    "id": "event_01",
                    "source": source,
                    "pitch_hz": pitch_hz,
                    "midi_note": 69 if pitch_hz == 440.0 else None,
                    "start_time_s": 0.0,
                    "duration_s": 0.5,
                    "confidence": 0.9,
                    "voicing_flag": True,
                    "edited_by_user": source == "manual",
                }
            ],
            "preprocessing_log": [],
        }
    )


def test_require_confirmation_rejects_manual_candidate() -> None:
    with pytest.raises(ConfirmationRequiredError, match=r"candidate\.source"):
        require_confirmation(_melody(source="manual"), _melody(), "A", "B")


def test_require_confirmation_rejects_empty_confirmer() -> None:
    with pytest.raises(ConfirmationRequiredError, match="confirmer must be a non-empty string"):
        require_confirmation(_melody(), _melody(), "  ", "reviewed")


def test_require_confirmation_rejects_empty_review_summary() -> None:
    with pytest.raises(
        ConfirmationRequiredError,
        match="review_summary must be a non-empty string",
    ):
        require_confirmation(_melody(), _melody(), "Reviewer", " ")


def test_require_confirmation_records_both_hashes() -> None:
    candidate = _melody()
    confirmed = _melody(pitch_hz=442.0)

    record = require_confirmation(candidate, confirmed, "Reviewer", "Adjusted pitch")

    assert record.candidate_hash == melody_hash(candidate)
    assert record.melody_hash == melody_hash(confirmed)
    assert record.candidate_hash != record.melody_hash


def test_write_then_read_round_trips(tmp_path: Path) -> None:
    candidate = _melody()
    confirmed = _melody(pitch_hz=442.0)
    record = require_confirmation(candidate, confirmed, "Reviewer", "Reviewed")

    paths = write_confirmation_pair(candidate, confirmed, record, tmp_path)
    loaded_candidate, loaded_confirmed, loaded_record = read_confirmation_pair(*paths)

    assert paths == (
        tmp_path / "candidate_melody.json",
        tmp_path / "confirmed_melody.json",
        tmp_path / "confirmation.json",
    )
    assert loaded_candidate == candidate
    assert loaded_confirmed == confirmed
    assert loaded_record == record


def test_read_rejects_tampered_candidate(tmp_path: Path) -> None:
    candidate = _melody()
    confirmed = _melody(pitch_hz=442.0)
    record = require_confirmation(candidate, confirmed, "Reviewer", "Reviewed")
    candidate_path, confirmed_path, record_path = write_confirmation_pair(
        candidate, confirmed, record, tmp_path
    )
    candidate_data = json.loads(candidate_path.read_text(encoding="utf-8"))
    candidate_data["events"][0]["pitch_hz"] = 441.0
    candidate_data["events"][0]["midi_note"] = None
    candidate_path.write_text(json.dumps(candidate_data), encoding="utf-8")

    with pytest.raises(ReproducibilityError, match="candidate melody hash mismatch"):
        read_confirmation_pair(candidate_path, confirmed_path, record_path)


def test_read_rejects_tampered_confirmed(tmp_path: Path) -> None:
    candidate = _melody()
    confirmed = _melody(pitch_hz=442.0)
    record = require_confirmation(candidate, confirmed, "Reviewer", "Reviewed")
    candidate_path, confirmed_path, record_path = write_confirmation_pair(
        candidate, confirmed, record, tmp_path
    )
    confirmed_data = json.loads(confirmed_path.read_text(encoding="utf-8"))
    confirmed_data["events"][0]["pitch_hz"] = 443.0
    confirmed_path.write_text(json.dumps(confirmed_data), encoding="utf-8")

    with pytest.raises(ReproducibilityError, match="confirmed melody hash mismatch"):
        read_confirmation_pair(candidate_path, confirmed_path, record_path)
