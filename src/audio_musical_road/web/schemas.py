"""Strict Pydantic v2 request and response models for the local web API.

The web layer is a thin transport boundary: it never implements physics,
geometry, segmentation, hashing, constraint, or DXF logic. It calls existing
core functions and returns their typed outputs or typed errors.
"""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from audio_musical_road.melody.schemas import Melody

SAFETY_NOTICE_SHORT = "Theoretical proposals only — not construction specifications."


class _Strict(BaseModel):
    """Base model with no extra request fields and no silent coercion."""

    model_config = ConfigDict(extra="forbid")


class HealthResponse(_Strict):
    """Service health and the safety boundary."""

    status: Literal["ok"] = "ok"
    version: str
    default_speed_kmh: float = 60.0
    safety_notice: str
    safety_notice_short: str = SAFETY_NOTICE_SHORT
    api: Literal["m11-web"] = "m11-web"


class TranscribeResponse(_Strict):
    """Unconfirmed candidate produced by ``transcribe_audio``."""

    run_id: str
    candidate_melody: Melody
    inspection: dict[str, object]
    unvoiced_frame_count: int
    short_note_rejection_count: int
    warnings: list[str]
    status: Literal["unconfirmed"] = "unconfirmed"
    estimator_name: str
    hop_length: int
    min_note_duration_s: float
    audio_file: str


class ConfirmRequest(_Strict):
    """Human confirmation request for a transcribed candidate."""

    run_id: str
    confirmer: str
    review_summary: str


class ConfirmResponse(_Strict):
    """Confirmation record returned after the human gate."""

    run_id: str
    candidate_hash: str
    melody_hash: str
    confirmed_utc: datetime
    confirmer: str
    review_summary: str
    status: Literal["confirmed"] = "confirmed"


class CompileRequest(_Strict):
    """Compile a confirmed transcribed run or an explicit manual melody.

    Exactly one of ``run_id`` and ``melody`` must be provided. A manual
    payload is accepted only when its source and every event source are
    ``manual``; transcribed payloads must use a run with a confirmation pair.
    """

    run_id: str | None = None
    melody: Melody | None = None
    speed_kmh: float = 60.0
    width_mm: float = 24.0
    depth_mm: float = 4.0
    preserve_rests: bool = False

    @model_validator(mode="after")
    def _validate_source_and_parameters(self) -> CompileRequest:
        if (self.run_id is None) == (self.melody is None):
            raise ValueError("provide exactly one of run_id or melody")
        if self.speed_kmh <= 0:
            raise ValueError("speed_kmh must be greater than 0")
        if self.width_mm <= 0:
            raise ValueError("width_mm must be greater than 0")
        if self.depth_mm <= 0:
            raise ValueError("depth_mm must be greater than 0")
        return self


class CompileResponse(_Strict):
    """Compiled project summary and available artifacts."""

    run_id: str
    project_hash: str
    speed_kmh: float
    event_count: int
    total_length_m: float
    hard_failures: int
    warnings: list[str]
    artifacts: list[str]
    safety_notice: str
    source_kind: Literal["manual", "transcribed"]
    confirmed: bool
    preserve_rests: bool


class AdvisorRequest(_Strict):
    """Request a read-only feasibility report for a run or inline melody."""

    run_id: str | None = Field(default=None, min_length=1)
    melody: Melody | None = None
    speed_kmh: float = Field(default=60.0, gt=0, allow_inf_nan=False)

    @model_validator(mode="after")
    def _validate_input_source(self) -> AdvisorRequest:
        if (self.run_id is None) == (self.melody is None):
            raise ValueError("provide exactly one of run_id or melody")
        return self


class AdvisorNote(_Strict):
    """Feasibility result for one event."""

    event_id: str
    pitch_hz: float
    repetition_distance_mm: float
    status: Literal["violation", "warning", "ok"]


class AdvisorResponse(_Strict):
    """Read-only feasibility report and optional remediation suggestions."""

    speed_kmh: float
    feasible: bool
    notes: list[AdvisorNote]
    max_pitch_hz: float
    min_repetition_distance_mm: float
    speed_violation: str | None
    suggested_semitone_shift: int | None
    suggested_speed_kmh: float | None
    safety_notice: str


class TransposeRequest(_Strict):
    """Request a logged semitone shift of a transcribed candidate."""

    run_id: str = Field(min_length=1)
    semitones: int = Field(ge=-24, le=24, strict=True)

    @model_validator(mode="after")
    def _validate_semitones(self) -> TransposeRequest:
        if self.semitones == 0:
            raise ValueError("semitones must be non-zero")
        return self


class TransposeResponse(_Strict):
    """Fresh, unconfirmed candidate produced by explicit transposition."""

    run_id: str
    candidate_melody: Melody
    status: Literal["unconfirmed"] = "unconfirmed"
    safety_notice: str


class ReproduceRequest(_Strict):
    """Reproducibility request for a compiled run."""

    run_id: str


class ReproduceResponse(_Strict):
    """Result of reproducing a compiled project."""

    run_id: str
    matched: bool
    expected_hash: str
    actual_hash: str
    details: str
    mismatched_links: list[str]


class DxfExportRequest(_Strict):
    """Proposal DXF export request with a human acknowledgment."""

    run_id: str
    reviewer: str = ""
    acknowledgment_text: str = ""


class DxfExportResponse(_Strict):
    """Proposal DXF export result."""

    run_id: str
    artifact_name: str
    layer_prefix_note: str
    safety_notice: str
    sha256: str
    reviewer: str
    acknowledged_utc: datetime
