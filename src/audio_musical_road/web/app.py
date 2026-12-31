"""FastAPI application and REST routes for the local engineering workbench.

The web layer is a thin transport boundary. Every computational step is an
existing core function; this module only isolates uploads, run storage,
HTTP status mapping, and the safety/gate responses.

Errors are raised as typed domain exceptions (or builtins for HTTP-level
validation) and mapped in the handlers below. This keeps ``src/`` free of
bare ``HTTPException`` raises while preserving clean 400/404/409/422 responses.
"""

from __future__ import annotations

import logging
import os
import shutil
from pathlib import Path
from typing import Annotated

from fastapi import (
    APIRouter,
    FastAPI,
    File,
    Form,
    Request,
    UploadFile,
    status,
)
from fastapi.concurrency import run_in_threadpool
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse

from audio_musical_road import __version__
from audio_musical_road.errors import (
    ConfirmationRequiredError,
    MissingFileError,
    MusicalRoadError,
    ReproducibilityError,
)
from audio_musical_road.melody.ingest import read_melody
from audio_musical_road.melody.schemas import Melody
from audio_musical_road.project.reproduce import reproduce
from audio_musical_road.safety import get_safety_banner
from audio_musical_road.web.advisor import advise_melody
from audio_musical_road.web.pipeline import (
    build_compiled_project,
    create_transposed_candidate,
    export_proposal_dxf,
    prepare_manual_compile,
    prepare_transcribed_compile,
    transcribe_to_run,
)
from audio_musical_road.web.schemas import (
    AdvisorRequest,
    AdvisorResponse,
    CompileRequest,
    CompileResponse,
    ConfirmRequest,
    ConfirmResponse,
    DxfExportRequest,
    DxfExportResponse,
    HealthResponse,
    ReproduceRequest,
    ReproduceResponse,
    TranscribeResponse,
    TransposeRequest,
    TransposeResponse,
)
from audio_musical_road.web.storage import (
    create_run,
    resolve_artifact,
    resolve_run,
)

logger = logging.getLogger("audio_musical_road.web")

MAX_UPLOAD_BYTES = 25 * 1024 * 1024
ALLOWED_AUDIO_SUFFIXES = frozenset(
    {".wav", ".flac", ".ogg", ".oga", ".mp3", ".m4a", ".aif", ".aiff"}
)
MEDIA_TYPES = {
    ".json": "application/json",
    ".svg": "image/svg+xml",
    ".csv": "text/csv; charset=utf-8",
    ".dxf": "application/octet-stream",
}


def _detail(exc: Exception) -> str:
    if isinstance(exc, ConfirmationRequiredError):
        return exc.message
    return str(exc)


async def _musical_error_handler(request: Request, exc: Exception) -> JSONResponse:
    if not isinstance(exc, MusicalRoadError):
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"detail": "Internal server error", "error": "InternalServerError"},
        )
    if isinstance(exc, (ConfirmationRequiredError, ReproducibilityError)):
        status_code = status.HTTP_409_CONFLICT
    elif isinstance(exc, MissingFileError):
        status_code = status.HTTP_404_NOT_FOUND
    else:
        status_code = status.HTTP_422_UNPROCESSABLE_ENTITY
    logger.warning("web error %s: %s", type(exc).__name__, _detail(exc))
    return JSONResponse(
        status_code=status_code,
        content={"detail": _detail(exc), "error": type(exc).__name__},
    )


async def _value_error_handler(request: Request, exc: Exception) -> JSONResponse:
    if not isinstance(exc, ValueError):
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"detail": "Internal server error", "error": "InternalServerError"},
        )
    logger.warning("web bad request: %s", exc)
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={"detail": str(exc), "error": "ValueError"},
    )


async def _file_not_found_handler(request: Request, exc: Exception) -> JSONResponse:
    if not isinstance(exc, FileNotFoundError):
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"detail": "Internal server error", "error": "InternalServerError"},
        )
    return JSONResponse(
        status_code=status.HTTP_404_NOT_FOUND,
        content={"detail": str(exc), "error": "FileNotFoundError"},
    )


async def _unhandled_error_handler(request: Request, exc: Exception) -> JSONResponse:
    logger.exception("unhandled web error")
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "Internal server error", "error": "InternalServerError"},
    )


def _cors_origins() -> list[str]:
    origins = ["http://localhost:5173", "http://127.0.0.1:5173"]
    configured = os.environ.get("ROAD_WEB_CORS_ORIGINS", "")
    for origin in configured.split(","):
        stripped = origin.strip()
        if stripped:
            origins.append(stripped)
    return origins


def _assert_manual_melody(melody: Melody) -> None:
    if melody.source != "manual" or any(event.source != "manual" for event in melody.events):
        raise ConfirmationRequiredError(
            "transcribed melodies require a confirmation pair; "
            "use a run_id after /api/melody/confirm"
        )


def create_app() -> FastAPI:
    """Build the FastAPI application."""
    application = FastAPI(
        title="Audio-to-Musical-Road Local Web API",
        version=__version__,
        description=(
            "Thin transport wrapper around the deterministic pipeline. "
            "All outputs are theoretical proposals, not construction specifications."
        ),
    )
    application.add_middleware(
        CORSMiddleware,
        allow_origins=_cors_origins(),
        allow_credentials=False,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["Content-Type", "Authorization"],
    )
    application.add_exception_handler(MusicalRoadError, _musical_error_handler)
    application.add_exception_handler(ValueError, _value_error_handler)
    application.add_exception_handler(FileNotFoundError, _file_not_found_handler)
    application.add_exception_handler(Exception, _unhandled_error_handler)

    api = APIRouter(prefix="/api")

    @api.get("/health", response_model=HealthResponse)
    def health() -> HealthResponse:
        return HealthResponse(
            version=__version__,
            default_speed_kmh=60.0,
            safety_notice=get_safety_banner(),
        )

    @api.post("/transcribe", response_model=TranscribeResponse)
    async def transcribe_endpoint(
        file: Annotated[UploadFile, File(...)],
        estimator: Annotated[str, Form()] = "pyin",
        hop_length: Annotated[int, Form()] = 512,
        min_note_duration_s: Annotated[float, Form()] = 0.08,
    ) -> TranscribeResponse:
        suffix = Path(file.filename or "").suffix.lower()
        if suffix not in ALLOWED_AUDIO_SUFFIXES:
            raise ValueError(
                f"unsupported audio extension {suffix or '<none>'!r}; "
                f"expected one of {', '.join(sorted(ALLOWED_AUDIO_SUFFIXES))}"
            )
        if file.size is not None and file.size > MAX_UPLOAD_BYTES:
            raise ValueError(f"upload exceeds the {MAX_UPLOAD_BYTES}-byte limit")
        data = await file.read(MAX_UPLOAD_BYTES + 1)
        await file.close()
        if not data:
            raise ValueError("uploaded file is empty")
        if len(data) > MAX_UPLOAD_BYTES:
            raise ValueError(f"upload exceeds the {MAX_UPLOAD_BYTES}-byte limit")

        run_dir, run_id = create_run()
        audio_path = run_dir / f"source_audio{suffix}"
        audio_path.write_bytes(data)
        try:
            result = await run_in_threadpool(
                transcribe_to_run,
                audio_path=audio_path,
                run_dir=run_dir,
                run_id=run_id,
                estimator_name=estimator,
                hop_length=hop_length,
                min_note_duration_s=min_note_duration_s,
            )
        except Exception:
            shutil.rmtree(run_dir, ignore_errors=True)
            logger.exception("transcription failed for run %s", run_id)
            raise
        logger.info("transcribed run %s with %d events", run_id, len(result.candidate.events))
        return TranscribeResponse(
            run_id=run_id,
            candidate_melody=result.candidate,
            inspection=result.inspection,
            unvoiced_frame_count=result.unvoiced_frame_count,
            short_note_rejection_count=result.short_note_rejection_count,
            warnings=list(result.warnings),
            estimator_name=estimator,
            hop_length=hop_length,
            min_note_duration_s=min_note_duration_s,
            audio_file=result.audio_file,
        )

    @api.post("/advise", response_model=AdvisorResponse)
    def advise_endpoint(request: AdvisorRequest) -> AdvisorResponse:
        if request.melody is not None:
            melody = request.melody
        else:
            assert request.run_id is not None
            run_dir = resolve_run(request.run_id)
            candidate_path = run_dir / "candidate_melody.json"
            manual_path = run_dir / "manual_melody.json"
            confirmed_path = run_dir / "confirmed_melody.json"
            melody_path = next(
                (path for path in (candidate_path, manual_path, confirmed_path) if path.is_file()),
                None,
            )
            if melody_path is None:
                raise ConfirmationRequiredError(
                    f"no melody found for run {request.run_id} — "
                    "transcribe or compile a melody first"
                )
            melody = read_melody(melody_path)
        return advise_melody(melody, request.speed_kmh)

    @api.post("/melody/transpose", response_model=TransposeResponse)
    def transpose_endpoint(request: TransposeRequest) -> TransposeResponse:
        source_run_dir = resolve_run(request.run_id)
        destination_run_dir, new_run_id = create_run()
        candidate = create_transposed_candidate(
            source_run_dir=source_run_dir,
            destination_run_dir=destination_run_dir,
            semitones=request.semitones,
        )
        logger.info(
            "created unconfirmed transposed run %s from %s (%+d semitones)",
            new_run_id,
            request.run_id,
            request.semitones,
        )
        return TransposeResponse(
            run_id=new_run_id,
            candidate_melody=candidate,
            safety_notice=get_safety_banner(),
        )

    @api.post("/melody/confirm", response_model=ConfirmResponse)
    def confirm_endpoint(request: ConfirmRequest) -> ConfirmResponse:
        from audio_musical_road.melody.ingest import read_melody
        from audio_musical_road.project.confirmation import (
            read_confirmation_pair,
            require_confirmation,
            write_confirmation_pair,
        )

        run_dir = resolve_run(request.run_id)
        candidate_path = run_dir / "candidate_melody.json"
        if not candidate_path.is_file():
            raise ConfirmationRequiredError(
                f"candidate melody not found for run {request.run_id} — run /api/transcribe first"
            )
        candidate = read_melody(candidate_path)
        try:
            record = require_confirmation(
                candidate,
                candidate,
                request.confirmer,
                request.review_summary,
            )
        except ConfirmationRequiredError as exc:
            raise ValueError(exc.message) from exc

        record_path = run_dir / "confirmation.json"
        confirmed_path = run_dir / "confirmed_melody.json"
        if record_path.is_file():
            _candidate, _confirmed, existing = read_confirmation_pair(
                candidate_path,
                confirmed_path,
                record_path,
            )
            logger.info("re-confirmation for run %s returned the existing record", request.run_id)
            return ConfirmResponse(
                run_id=request.run_id,
                candidate_hash=existing.candidate_hash,
                melody_hash=existing.melody_hash,
                confirmed_utc=existing.confirmed_utc,
                confirmer=existing.confirmer,
                review_summary=existing.review_summary,
            )

        write_confirmation_pair(candidate, candidate, record, run_dir, overwrite=True)
        logger.info("confirmed run %s by %s", request.run_id, request.confirmer.strip())
        return ConfirmResponse(
            run_id=request.run_id,
            candidate_hash=record.candidate_hash,
            melody_hash=record.melody_hash,
            confirmed_utc=record.confirmed_utc,
            confirmer=record.confirmer,
            review_summary=record.review_summary,
        )

    @api.post("/compile", response_model=CompileResponse)
    def compile_endpoint(request: CompileRequest) -> CompileResponse:
        if request.run_id is not None:
            run_dir = resolve_run(request.run_id)
            inputs = prepare_transcribed_compile(run_dir)
            melody = inputs.confirmed
            confirmation = inputs.candidate
            track = inputs.track
            source_path = inputs.source_path
            run_id = request.run_id
            confirmed = True
            source_kind = "transcribed"
        else:
            assert request.melody is not None
            _assert_manual_melody(request.melody)
            run_dir, run_id = create_run()
            inputs = prepare_manual_compile(run_dir, request.melody)
            melody = inputs.melody
            confirmation = None
            track = None
            source_path = inputs.source_path
            confirmed = False
            source_kind = "manual"

        project, layout, report = build_compiled_project(
            run_dir=run_dir,
            melody=melody,
            confirmation=confirmation,
            track=track,
            source_path=source_path,
            speed_kmh=request.speed_kmh,
            width_mm=request.width_mm,
            depth_mm=request.depth_mm,
            preserve_rests=request.preserve_rests,
        )
        logger.info(
            "compiled run %s project %s with %d events",
            run_id,
            project.project_hash[:12],
            len(melody.events),
        )
        return CompileResponse(
            run_id=run_id,
            project_hash=project.project_hash,
            speed_kmh=request.speed_kmh,
            event_count=len(melody.events),
            total_length_m=float(layout.total_length_m),
            hard_failures=len(report.hard_failures),
            warnings=[warning.message for warning in report.warnings],
            artifacts=["project.json", "preview.svg", "grooves.csv"],
            safety_notice=get_safety_banner(),
            source_kind=source_kind,
            confirmed=confirmed,
            preserve_rests=request.preserve_rests,
        )

    @api.post("/reproduce", response_model=ReproduceResponse)
    def reproduce_endpoint(request: ReproduceRequest) -> ReproduceResponse:
        run_dir = resolve_run(request.run_id)
        project_path = run_dir / "compiled" / "project.json"
        if not project_path.is_file():
            raise ConfirmationRequiredError(
                f"no compiled project for run {request.run_id} — run /api/compile first"
            )
        try:
            result = reproduce(project_path, strict=False)
        except (ConfirmationRequiredError, ReproducibilityError, MissingFileError):
            raise
        except MusicalRoadError as exc:
            raise ConfirmationRequiredError(_detail(exc)) from exc
        return ReproduceResponse(
            run_id=request.run_id,
            matched=result.matched,
            expected_hash=result.project_hash_expected,
            actual_hash=result.project_hash_actual,
            details=result.details,
            mismatched_links=list(result.mismatched_links),
        )

    @api.post("/export/dxf", response_model=DxfExportResponse)
    def export_dxf_endpoint(request: DxfExportRequest) -> DxfExportResponse:
        if not request.reviewer.strip():
            raise ValueError("reviewer must be a non-empty string")
        if not request.acknowledgment_text.strip():
            raise ValueError("acknowledgment_text must be a non-empty string")
        run_dir = resolve_run(request.run_id)
        project_path = run_dir / "compiled" / "project.json"
        if not project_path.is_file():
            raise ConfirmationRequiredError(
                f"no compiled project for run {request.run_id} — run /api/compile first"
            )
        result = reproduce(project_path, strict=False)
        if not result.matched:
            raise ConfirmationRequiredError(
                f"reproduce did not match; refusing proposal DXF export: {result.details}"
            )
        dxf_path, dxf_hash, acknowledged_utc = export_proposal_dxf(
            project_path=project_path,
            reviewer=request.reviewer,
            acknowledgment_text=request.acknowledgment_text,
        )
        logger.info(
            "exported proposal DXF for run %s by %s (%s)",
            request.run_id,
            request.reviewer.strip(),
            dxf_path.name,
        )
        return DxfExportResponse(
            run_id=request.run_id,
            artifact_name=dxf_path.name,
            layer_prefix_note=(
                "All entities are on PROPOSAL_* layers; the PROPOSAL layer carries "
                "the safety banner. This is a review medium, not a construction specification."
            ),
            safety_notice=get_safety_banner(),
            sha256=dxf_hash,
            reviewer=request.reviewer.strip(),
            acknowledged_utc=acknowledged_utc,
        )

    @api.get("/runs/{run_id}/artifacts/{filename}")
    def download_artifact(run_id: str, filename: str) -> FileResponse:
        path = resolve_artifact(run_id, filename)
        return FileResponse(
            path,
            media_type=MEDIA_TYPES.get(path.suffix.lower(), "application/octet-stream"),
            filename=filename,
        )

    application.include_router(api)
    return application


app = create_app()
