from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import soundfile as sf
from typer.testing import CliRunner

from audio_musical_road.cli import app
from audio_musical_road.melody.ingest import write_melody_json
from audio_musical_road.melody.schemas import Melody
from audio_musical_road.project.confirmation import require_confirmation, write_confirmation_pair


def _make_candidate() -> Melody:
    return Melody.model_validate(
        {
            "schema_version": "1.0",
            "melody_id": "transcribed_test",
            "source": "transcribed",
            "events": [
                {
                    "id": "event_01",
                    "source": "transcribed",
                    "pitch_hz": 440.0,
                    "midi_note": 69,
                    "start_time_s": 0.0,
                    "duration_s": 1.0,
                    "confidence": 0.9,
                    "voicing_flag": True,
                    "edited_by_user": False,
                }
            ],
            "preprocessing_log": [],
        }
    )


def _make_tone_wav(path: Path) -> Path:
    sample_rate_hz = 44100
    time_s = np.linspace(
        0.0,
        1.0,
        sample_rate_hz,
        endpoint=False,
        dtype=np.float32,
    )
    sf.write(path, 0.5 * np.sin(2.0 * np.pi * 440.0 * time_s), sample_rate_hz)
    return path


def _compile_args(melody_path: Path, output_dir: Path) -> list[str]:
    return [
        "compile",
        str(melody_path),
        "--speed-kmh",
        "50",
        "--width-mm",
        "24",
        "--depth-mm",
        "4",
        "--out",
        str(output_dir),
        "--force",
    ]


def test_transcribed_melody_requires_confirmation_in_compile(tmp_path: Path) -> None:
    candidate_path = tmp_path / "candidate_melody.json"
    write_melody_json(_make_candidate(), candidate_path)

    result = CliRunner().invoke(app, _compile_args(candidate_path, tmp_path / "out"))

    assert result.exit_code == 1
    assert "transcribed melody requires a confirmation record" in result.stderr


def test_transcribed_melody_with_require_confirmation_fails_without_record(
    tmp_path: Path,
) -> None:
    candidate_path = tmp_path / "candidate_melody.json"
    write_melody_json(_make_candidate(), candidate_path)
    args = _compile_args(candidate_path, tmp_path / "out")
    args.append("--require-confirmation")

    result = CliRunner().invoke(app, args)

    assert result.exit_code == 1
    assert "confirmation file not found" in result.stderr


def test_transcribed_melody_with_require_confirmation_fails_on_hash_mismatch(
    tmp_path: Path,
) -> None:
    candidate = _make_candidate()
    record = require_confirmation(candidate, candidate, "Reviewer", "Reviewed")
    candidate_path, confirmed_path, _record_path = write_confirmation_pair(
        candidate, candidate, record, tmp_path
    )
    confirmed_data = json.loads(confirmed_path.read_text(encoding="utf-8"))
    confirmed_data["events"][0]["pitch_hz"] = 441.0
    confirmed_data["events"][0]["midi_note"] = None
    confirmed_path.write_text(json.dumps(confirmed_data), encoding="utf-8")
    args = _compile_args(confirmed_path, tmp_path / "out")
    args.append("--require-confirmation")

    result = CliRunner().invoke(app, args)

    assert candidate_path.exists()
    assert result.exit_code == 1
    assert "ReproducibilityError" in result.stderr


def test_transcribed_melody_with_require_confirmation_succeeds_with_record(
    tmp_path: Path,
) -> None:
    audio_path = _make_tone_wav(tmp_path / "tone.wav")
    transcription_dir = tmp_path / "transcription"
    runner = CliRunner()
    transcribe_result = runner.invoke(
        app,
        ["transcribe", str(audio_path), "--out", str(transcription_dir), "--force"],
    )
    assert transcribe_result.exit_code == 0, transcribe_result.stderr

    confirm_result = runner.invoke(
        app,
        [
            "melody",
            "confirm",
            str(transcription_dir / "candidate_melody.json"),
            "--as",
            "test-runner",
            "--note",
            "Reviewed synthetic test melody",
            "--out",
            str(transcription_dir),
            "--force",
        ],
    )
    assert confirm_result.exit_code == 0, confirm_result.stderr

    project_dir = tmp_path / "compiled"
    compile_args = _compile_args(transcription_dir / "confirmed_melody.json", project_dir)
    compile_args.extend(
        [
            "--require-confirmation",
            "--project-out",
            str(project_dir),
        ]
    )
    compile_result = runner.invoke(app, compile_args)

    assert compile_result.exit_code == 0, compile_result.stderr
    assert (project_dir / "project.json").is_file()
    reproduce_result = runner.invoke(app, ["reproduce", str(project_dir / "project.json")])
    assert reproduce_result.exit_code == 0, reproduce_result.stderr


def test_transcribe_does_not_write_confirmed_melody(tmp_path: Path) -> None:
    audio_path = _make_tone_wav(tmp_path / "tone.wav")
    output_dir = tmp_path / "transcription"

    result = CliRunner().invoke(
        app,
        ["transcribe", str(audio_path), "--out", str(output_dir), "--force"],
    )

    assert result.exit_code == 0, result.stderr
    assert (output_dir / "candidate_melody.json").is_file()
    assert not (output_dir / "confirmed_melody.json").exists()
