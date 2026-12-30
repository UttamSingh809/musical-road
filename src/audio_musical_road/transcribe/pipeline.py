"""Audio-to-candidate-melody transcription pipeline."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from audio_musical_road.errors import MusicalRoadError
from audio_musical_road.ingest.audio import AudioInspection, inspect_audio, load_audio
from audio_musical_road.melody.schemas import Melody, PreprocessingStep
from audio_musical_road.transcribe.estimators.base import PitchTrack
from audio_musical_road.transcribe.registry import get_estimator
from audio_musical_road.transcribe.segmentation import frames_to_events


@dataclass(frozen=True)
class CandidateMelody:
    """Unconfirmed melody candidate and the evidence produced during transcription."""

    melody: Melody
    inspection: AudioInspection
    track: PitchTrack
    unvoiced_frame_count: int
    short_note_rejection_count: int
    warnings: tuple[str, ...]


def transcribe_audio(
    path: Path,
    estimator_name: str = "pyin",
    hop_length: int = 512,
    min_note_duration_s: float = 0.08,
) -> CandidateMelody:
    """Transcribe an audio file into an unconfirmed candidate melody.

    This function does not write files, request confirmation, or compile
    a layout. Every returned event is marked as estimator-produced.

    Args:
        path: Audio input path.
        estimator_name: Registered pitch estimator to use.
        hop_length: Estimator hop length in samples.
        min_note_duration_s: Minimum retained note duration, in seconds.

    Returns:
        CandidateMelody containing the candidate, audio inspection, pitch
        track, rejection counts, and transcription warnings.

    Raises:
        MusicalRoadError: If transcription produces no usable note events.
    """
    inspection = inspect_audio(path)
    samples, sr_hz = load_audio(path)
    estimator = get_estimator(estimator_name)
    track = estimator.estimate(samples, sr_hz, hop_length)
    events, unvoiced_count, short_count = frames_to_events(
        track,
        min_note_duration_s=min_note_duration_s,
    )
    if not events:
        raise MusicalRoadError(
            f"transcription produced no note events for {path} "
            f"(unvoiced frames: {unvoiced_count}, short-note rejections: {short_count}) — "
            "provide audio containing a clear, sustained melody"
        )

    warnings: list[str] = []
    if inspection.clipped:
        warnings.append("input audio is clipped; transcription may be unreliable")
    if inspection.silence_ranges_s:
        total_silence_s = sum(end_s - start_s for start_s, end_s in inspection.silence_ranges_s)
        if total_silence_s > 0.5 * inspection.duration_s:
            warnings.append("audio is mostly silence; transcription may be poor")

    melody = Melody(
        schema_version="1.0",
        melody_id=f"tr_{inspection.sha256[:8]}",
        source="transcribed",
        events=events,
        preprocessing_log=[
            PreprocessingStep(
                name="transcribe",
                timestamp_utc=datetime.now(UTC),
                details={
                    "estimator": track.estimator_name,
                    "estimator_version": track.estimator_version,
                    "hop_length": hop_length,
                    "min_note_duration_s": min_note_duration_s,
                },
            )
        ],
    )

    return CandidateMelody(
        melody=melody,
        inspection=inspection,
        track=track,
        unvoiced_frame_count=unvoiced_count,
        short_note_rejection_count=short_count,
        warnings=tuple(warnings),
    )
