"""Human confirmation records for transcribed melodies."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, datetime
from json import JSONDecodeError
from pathlib import Path
from typing import cast

from pydantic import ValidationError

from audio_musical_road.errors import ConfirmationRequiredError, ReproducibilityError
from audio_musical_road.melody.schemas import Melody
from audio_musical_road.project.hashing import canonical_json_bytes, sha256_of_json


@dataclass(frozen=True)
class ConfirmationRecord:
    """Human attestation linking an unconfirmed candidate to a reviewed melody."""

    candidate_hash: str
    melody_hash: str
    confirmed_utc: datetime
    confirmer: str
    review_summary: str


def melody_hash(melody: Melody) -> str:
    """Compute the canonical SHA-256 hash of a melody."""
    return sha256_of_json(melody.model_dump(mode="json"))


def require_confirmation(
    candidate: Melody,
    confirmed: Melody,
    confirmer: str,
    review_summary: str,
) -> ConfirmationRecord:
    """Create a record for an explicit human review of a transcribed candidate."""
    if candidate.source != "transcribed":
        raise ConfirmationRequiredError(
            f"candidate.source must be 'transcribed', got {candidate.source!r}"
        )
    if confirmed.source != "transcribed":
        raise ConfirmationRequiredError(
            f"confirmed.source must be 'transcribed', got {confirmed.source!r}"
        )
    if not confirmer.strip():
        raise ConfirmationRequiredError("confirmer must be a non-empty string")
    if not review_summary.strip():
        raise ConfirmationRequiredError("review_summary must be a non-empty string")

    return ConfirmationRecord(
        candidate_hash=melody_hash(candidate),
        melody_hash=melody_hash(confirmed),
        confirmed_utc=datetime.now(UTC),
        confirmer=confirmer,
        review_summary=review_summary,
    )


def write_confirmation_pair(
    candidate: Melody,
    confirmed: Melody,
    record: ConfirmationRecord,
    out_dir: Path,
    *,
    overwrite: bool = False,
) -> tuple[Path, Path, Path]:
    """Write candidate, confirmed melody, and confirmation record JSON files.

    Args:
        candidate: Original estimator-produced melody.
        confirmed: Human-reviewed melody.
        record: Record linking both melodies by hash.
        out_dir: Directory receiving all three JSON files.
        overwrite: Whether existing confirmation files may be replaced.

    Returns:
        Paths to candidate_melody.json, confirmed_melody.json, and
        confirmation.json, in that order.
    """
    candidate_path = out_dir / "candidate_melody.json"
    confirmed_path = out_dir / "confirmed_melody.json"
    record_path = out_dir / "confirmation.json"

    if record.candidate_hash != melody_hash(candidate):
        raise ReproducibilityError(
            what="candidate melody",
            expected_hash=record.candidate_hash,
            got_hash=melody_hash(candidate),
        )
    if record.melody_hash != melody_hash(confirmed):
        raise ReproducibilityError(
            what="confirmed melody",
            expected_hash=record.melody_hash,
            got_hash=melody_hash(confirmed),
        )

    if not overwrite:
        for path in (candidate_path, confirmed_path, record_path):
            if path.exists():
                raise ConfirmationRequiredError(
                    f"refusing to overwrite {path}; pass overwrite=True"
                )

    out_dir.mkdir(parents=True, exist_ok=True)
    candidate_path.write_bytes(canonical_json_bytes(candidate.model_dump(mode="json")))
    confirmed_path.write_bytes(canonical_json_bytes(confirmed.model_dump(mode="json")))
    record_path.write_bytes(
        canonical_json_bytes(
            {
                "candidate_hash": record.candidate_hash,
                "melody_hash": record.melody_hash,
                "confirmed_utc": record.confirmed_utc,
                "confirmer": record.confirmer,
                "review_summary": record.review_summary,
            }
        )
    )
    return candidate_path, confirmed_path, record_path


def _read_melody(path: Path, label: str) -> Melody:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
        return Melody.model_validate(value)
    except (OSError, JSONDecodeError, ValidationError) as exc:
        raise ConfirmationRequiredError(
            f"{label} melody file {path} is invalid: {exc} — "
            "rerun transcription or restore the reviewed melody JSON"
        ) from exc


def read_confirmation_pair(
    candidate_path: Path,
    confirmed_path: Path,
    record_path: Path,
) -> tuple[Melody, Melody, ConfirmationRecord]:
    """Read and hash-verify a candidate, confirmed melody, and record triple.

    Args:
        candidate_path: Path to candidate_melody.json.
        confirmed_path: Path to confirmed_melody.json.
        record_path: Path to confirmation.json.

    Returns:
        Candidate melody, confirmed melody, and parsed confirmation record.

    Raises:
        ConfirmationRequiredError: If any required file or record is invalid.
        ReproducibilityError: If either melody does not match its recorded hash.
    """
    for path in (candidate_path, confirmed_path, record_path):
        if not path.is_file():
            raise ConfirmationRequiredError(
                f"confirmation file not found: {path} — run `road melody confirm` "
                "to create the confirmation pair"
            )

    candidate = _read_melody(candidate_path, "candidate")
    confirmed = _read_melody(confirmed_path, "confirmed")

    try:
        raw_record = json.loads(record_path.read_text(encoding="utf-8"))
    except (OSError, JSONDecodeError) as exc:
        raise ConfirmationRequiredError(
            f"confirmation record {record_path} is invalid: {exc} — "
            "recreate it with `road melody confirm`"
        ) from exc
    if not isinstance(raw_record, dict):
        raise ConfirmationRequiredError(
            f"confirmation record {record_path} must contain a JSON object — "
            "recreate it with `road melody confirm`"
        )
    record_data = cast(dict[str, object], raw_record)

    candidate_hash = record_data.get("candidate_hash")
    confirmed_hash = record_data.get("melody_hash")
    confirmed_utc = record_data.get("confirmed_utc")
    confirmer = record_data.get("confirmer")
    review_summary = record_data.get("review_summary")
    if (
        not isinstance(candidate_hash, str)
        or not isinstance(confirmed_hash, str)
        or not isinstance(confirmed_utc, str)
        or not isinstance(confirmer, str)
        or not isinstance(review_summary, str)
    ):
        raise ConfirmationRequiredError(
            f"confirmation record {record_path} is missing valid required fields — "
            "recreate it with `road melody confirm`"
        )

    try:
        record = ConfirmationRecord(
            candidate_hash=candidate_hash,
            melody_hash=confirmed_hash,
            confirmed_utc=datetime.fromisoformat(confirmed_utc),
            confirmer=confirmer,
            review_summary=review_summary,
        )
    except ValueError as exc:
        raise ConfirmationRequiredError(
            f"confirmation timestamp in {record_path} is invalid: {exc} — "
            "recreate it with `road melody confirm`"
        ) from exc

    candidate_hash = melody_hash(candidate)
    if candidate_hash != record.candidate_hash:
        raise ReproducibilityError(
            what="candidate melody",
            expected_hash=record.candidate_hash,
            got_hash=candidate_hash,
        )

    confirmed_hash = melody_hash(confirmed)
    if confirmed_hash != record.melody_hash:
        raise ReproducibilityError(
            what="confirmed melody",
            expected_hash=record.melody_hash,
            got_hash=confirmed_hash,
        )

    return candidate, confirmed, record
