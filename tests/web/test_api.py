"""Backend API tests for the M11 local web layer.

Audio is synthesized at test time with ``soundfile.write``; no WAV fixture
is committed to the repository.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import numpy as np
import pytest
import soundfile as sf

pytest.importorskip("fastapi")

from fastapi.testclient import TestClient

from audio_musical_road.web.app import app

RUN_ID_RE = re.compile(r"^[a-f0-9]{16}$")


@pytest.fixture()
def run_root(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    root = tmp_path / "runs"
    monkeypatch.setenv("ROAD_WEB_RUN_DIR", str(root))
    return root


@pytest.fixture()
def client(run_root: Path):
    with TestClient(app) as test_client:
        yield test_client


def _write_tone(
    path: Path,
    *,
    frequency_hz: float = 440.0,
    duration_s: float = 2.0,
    sample_rate_hz: int = 44100,
    amplitude: float = 0.5,
) -> Path:
    samples = np.linspace(
        0.0,
        duration_s,
        int(sample_rate_hz * duration_s),
        endpoint=False,
        dtype=np.float32,
    )
    waveform = (amplitude * np.sin(2.0 * np.pi * frequency_hz * samples)).astype(np.float32)
    sf.write(path, waveform, sample_rate_hz, subtype="PCM_16")
    return path


def _transcribe(client: TestClient, audio_path: Path) -> dict[str, object]:
    response = client.post(
        "/api/transcribe",
        files={"file": (audio_path.name, audio_path.read_bytes(), "audio/wav")},
        data={
            "estimator": "pyin",
            "hop_length": "512",
            "min_note_duration_s": "0.08",
        },
    )
    assert response.status_code == 200, response.text
    return response.json()


def _compile(client: TestClient, run_id: str, **overrides: object) -> dict[str, object]:
    payload: dict[str, object] = {
        "run_id": run_id,
        "speed_kmh": 60.0,
        "width_mm": 24.0,
        "depth_mm": 4.0,
    }
    payload.update(overrides)
    response = client.post("/api/compile", json=payload)
    assert response.status_code == 200, response.text
    return response.json()


def _manual_melody() -> dict[str, object]:
    return {
        "schema_version": "1.0",
        "melody_id": "manual_api_test",
        "source": "manual",
        "preprocessing_log": [],
        "events": [
            {
                "id": "manual_1",
                "source": "manual",
                "pitch_hz": 261.6256,
                "midi_note": 60,
                "start_time_s": 0.0,
                "duration_s": 0.6,
                "confidence": 1.0,
                "voicing_flag": True,
                "edited_by_user": True,
            },
            {
                "id": "manual_2",
                "source": "manual",
                "pitch_hz": 293.6648,
                "midi_note": 62,
                "start_time_s": 0.6,
                "duration_s": 0.6,
                "confidence": 1.0,
                "voicing_flag": True,
                "edited_by_user": True,
            },
            {
                "id": "manual_3",
                "source": "manual",
                "pitch_hz": 329.6276,
                "midi_note": 64,
                "start_time_s": 1.2,
                "duration_s": 0.6,
                "confidence": 1.0,
                "voicing_flag": True,
                "edited_by_user": True,
            },
        ],
    }


def test_health_includes_safety_notice_and_60kmh_default(client: TestClient) -> None:
    response = client.get("/api/health")
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["default_speed_kmh"] == 60.0
    assert "not a construction specification" in payload["safety_notice"]
    assert payload["safety_notice_short"] == (
        "Theoretical proposals only — not construction specifications."
    )


def test_transcribe_writes_candidate_only_never_confirmed(
    client: TestClient, run_root: Path, tmp_path: Path
) -> None:
    audio = _write_tone(tmp_path / "tone.wav")
    payload = _transcribe(client, audio)

    assert payload["status"] == "unconfirmed"
    assert RUN_ID_RE.fullmatch(str(payload["run_id"]))
    candidate = payload["candidate_melody"]
    assert candidate["source"] == "transcribed"
    assert candidate["events"]
    assert payload["inspection"]["duration_s"] > 0.0
    assert payload["inspection"]["estimator_name"] == "pyin"

    run_dir = run_root / str(payload["run_id"])
    assert (run_dir / "candidate_melody.json").is_file()
    assert (run_dir / "inspection.json").is_file()
    assert not (run_dir / "confirmed_melody.json").exists()
    assert not (run_dir / "confirmation.json").exists()
    assert not (run_dir / "pitch_track.json").exists()
    assert {path.name for path in run_dir.iterdir()} <= {
        "source_audio.wav",
        "candidate_melody.json",
        "inspection.json",
    }


def test_compile_blocks_unconfirmed_transcribed_melody(client: TestClient, tmp_path: Path) -> None:
    audio = _write_tone(tmp_path / "tone.wav")
    payload = _transcribe(client, audio)

    response = client.post(
        "/api/compile",
        json={
            "run_id": payload["run_id"],
            "speed_kmh": 60.0,
            "width_mm": 24.0,
            "depth_mm": 4.0,
        },
    )
    assert response.status_code == 409
    assert "confirmation file not found" in response.json()["detail"]


def test_confirm_then_compile_succeeds_and_returns_hashes(
    client: TestClient, run_root: Path, tmp_path: Path
) -> None:
    audio = _write_tone(tmp_path / "tone.wav")
    transcribed = _transcribe(client, audio)
    run_id = str(transcribed["run_id"])

    confirm = client.post(
        "/api/melody/confirm",
        json={
            "run_id": run_id,
            "confirmer": "Reviewer A",
            "review_summary": "Reviewed synthetic candidate",
        },
    )
    assert confirm.status_code == 200, confirm.text
    confirmed = confirm.json()
    assert confirmed["status"] == "confirmed"
    assert len(confirmed["candidate_hash"]) == 64
    assert len(confirmed["melody_hash"]) == 64
    assert confirmed["candidate_hash"] == confirmed["melody_hash"]

    compiled = _compile(client, run_id)
    assert compiled["source_kind"] == "transcribed"
    assert compiled["confirmed"] is True
    assert compiled["hard_failures"] == 0
    assert len(compiled["project_hash"]) == 64
    assert {"project.json", "preview.svg", "grooves.csv"} <= set(compiled["artifacts"])
    assert "not a construction specification" in compiled["safety_notice"]

    run_dir = run_root / run_id
    compiled_dir = run_dir / "compiled"
    assert (compiled_dir / "project.json").is_file()
    assert (compiled_dir / "preview.svg").is_file()
    assert (compiled_dir / "grooves.csv").is_file()
    assert (compiled_dir / "candidate_melody.json").is_file()
    assert (compiled_dir / "confirmed_melody.json").is_file()
    assert (compiled_dir / "confirmation.json").is_file()


def test_reproduce_matches_compiled_project(client: TestClient, tmp_path: Path) -> None:
    audio = _write_tone(tmp_path / "tone.wav")
    run_id = str(_transcribe(client, audio)["run_id"])
    confirm = client.post(
        "/api/melody/confirm",
        json={
            "run_id": run_id,
            "confirmer": "Reviewer A",
            "review_summary": "Reviewed synthetic candidate",
        },
    )
    assert confirm.status_code == 200, confirm.text
    _compile(client, run_id)

    response = client.post("/api/reproduce", json={"run_id": run_id})
    assert response.status_code == 200, response.text
    payload = response.json()
    assert payload["matched"] is True
    assert payload["expected_hash"] == payload["actual_hash"]
    assert payload["mismatched_links"] == []


def test_dxf_export_requires_acknowledgment(
    client: TestClient, run_root: Path, tmp_path: Path
) -> None:
    import ezdxf

    audio = _write_tone(tmp_path / "tone.wav")
    run_id = str(_transcribe(client, audio)["run_id"])
    confirm = client.post(
        "/api/melody/confirm",
        json={
            "run_id": run_id,
            "confirmer": "Reviewer A",
            "review_summary": "Reviewed synthetic candidate",
        },
    )
    assert confirm.status_code == 200, confirm.text
    _compile(client, run_id)

    empty = client.post(
        "/api/export/dxf",
        json={"run_id": run_id, "reviewer": "", "acknowledgment_text": ""},
    )
    assert empty.status_code == 400

    valid = client.post(
        "/api/export/dxf",
        json={
            "run_id": run_id,
            "reviewer": "Reviewer A",
            "acknowledgment_text": (
                "I acknowledge that this is a theoretical proposal, not a "
                "construction specification."
            ),
        },
    )
    assert valid.status_code == 200, valid.text
    exported = valid.json()
    assert exported["artifact_name"] == "proposal.dxf"
    assert "PROPOSAL" in exported["layer_prefix_note"]
    assert "not a construction specification" in exported["safety_notice"]

    dxf_path = run_root / run_id / "compiled" / "proposal.dxf"
    assert dxf_path.is_file()
    document = ezdxf.readfile(dxf_path)
    layers = {entity.dxf.layer for entity in document.modelspace()}
    assert layers
    assert all(layer.startswith("PROPOSAL") for layer in layers)
    assert "PROPOSAL" in layers
    texts = [entity.dxf.text for entity in document.modelspace() if entity.dxftype() == "TEXT"]
    assert any("not a construction specification" in text for text in texts)


def test_artifact_endpoint_blocks_path_traversal(
    client: TestClient, run_root: Path, tmp_path: Path
) -> None:
    audio = _write_tone(tmp_path / "tone.wav")
    run_id = str(_transcribe(client, audio)["run_id"])
    confirm = client.post(
        "/api/melody/confirm",
        json={
            "run_id": run_id,
            "confirmer": "Reviewer A",
            "review_summary": "Reviewed synthetic candidate",
        },
    )
    assert confirm.status_code == 200, confirm.text
    _compile(client, run_id)

    for url in (
        f"/api/runs/{run_id}/artifacts/../../pyproject.toml",
        f"/api/runs/{run_id}/artifacts/..%2F..%2Fpyproject.toml",
        f"/api/runs/{run_id}/artifacts/%2e%2e%2f%2e%2e%2fpyproject.toml",
    ):
        response = client.get(url)
        assert response.status_code in (400, 404), (url, response.text)

    assert client.get(f"/api/runs/{run_id}/artifacts/secrets.json").status_code == 404
    assert client.get("/api/runs/not-a-run/artifacts/project.json").status_code == 400

    valid = client.get(f"/api/runs/{run_id}/artifacts/project.json")
    assert valid.status_code == 200
    assert "project_hash" in valid.json()


def test_manual_compile_succeeds_and_reproduces(client: TestClient, run_root: Path) -> None:
    response = client.post(
        "/api/compile",
        json={
            "melody": _manual_melody(),
            "speed_kmh": 60.0,
            "width_mm": 24.0,
            "depth_mm": 4.0,
        },
    )
    assert response.status_code == 200, response.text
    compiled = response.json()
    assert compiled["source_kind"] == "manual"
    assert compiled["confirmed"] is False
    assert compiled["hard_failures"] == 0

    reproduce = client.post("/api/reproduce", json={"run_id": compiled["run_id"]})
    assert reproduce.status_code == 200, reproduce.text
    assert reproduce.json()["matched"] is True


def test_compile_preserves_requested_rests_and_reproduces(
    client: TestClient, run_root: Path
) -> None:
    melody = _manual_melody()
    melody["events"][1]["start_time_s"] = 0.7
    melody["events"][2]["start_time_s"] = 1.4
    base_payload = {
        "melody": melody,
        "speed_kmh": 60.0,
        "width_mm": 24.0,
        "depth_mm": 4.0,
    }

    packed_response = client.post("/api/compile", json=base_payload)
    assert packed_response.status_code == 200, packed_response.text
    packed = packed_response.json()
    assert packed["preserve_rests"] is False

    preserved_response = client.post(
        "/api/compile",
        json={**base_payload, "preserve_rests": True},
    )
    assert preserved_response.status_code == 200, preserved_response.text
    preserved = preserved_response.json()
    assert preserved["preserve_rests"] is True
    assert preserved["total_length_m"] > packed["total_length_m"] + 3.0

    packed_project = json.loads(
        (run_root / packed["run_id"] / "compiled" / "project.json").read_text(encoding="utf-8")
    )
    packed_svg = (run_root / packed["run_id"] / "compiled" / "preview.svg").read_text(
        encoding="utf-8"
    )
    preserved_project_path = run_root / preserved["run_id"] / "compiled" / "project.json"
    preserved_project = json.loads(preserved_project_path.read_text(encoding="utf-8"))
    preserved_svg = (run_root / preserved["run_id"] / "compiled" / "preview.svg").read_text(
        encoding="utf-8"
    )
    assert "preserve_rests" not in packed_project["design_parameters"]
    assert preserved_project["design_parameters"]["preserve_rests"] is True
    assert "REST" not in packed_svg
    assert "REST" in preserved_svg

    reproduce_response = client.post("/api/reproduce", json={"run_id": preserved["run_id"]})
    assert reproduce_response.status_code == 200, reproduce_response.text
    assert reproduce_response.json()["matched"] is True


def test_manual_compile_rejects_transcribed_payload(
    client: TestClient,
) -> None:
    melody = _manual_melody()
    melody["source"] = "transcribed"
    melody["events"][0]["source"] = "transcribed"
    response = client.post("/api/compile", json={"melody": melody})
    assert response.status_code == 409
    assert "confirmation pair" in response.json()["detail"]


def test_compile_requires_run_id_or_manual_melody(client: TestClient) -> None:
    response = client.post(
        "/api/compile",
        json={"speed_kmh": 60.0, "width_mm": 24.0, "depth_mm": 4.0},
    )
    assert response.status_code == 422


def test_confirm_rejects_empty_confirmer(client: TestClient, tmp_path: Path) -> None:
    audio = _write_tone(tmp_path / "tone.wav")
    run_id = str(_transcribe(client, audio)["run_id"])
    response = client.post(
        "/api/melody/confirm",
        json={"run_id": run_id, "confirmer": "   ", "review_summary": "Reviewed"},
    )
    assert response.status_code == 400


def test_advisor_flags_e5_and_suggests_a_feasible_downward_shift(
    client: TestClient,
) -> None:
    melody = _manual_melody()
    melody["events"].append(
        {
            **melody["events"][-1],
            "id": "manual_high",
            "pitch_hz": 659.25,
            "midi_note": None,
            "start_time_s": 1.8,
        }
    )
    response = client.post(
        "/api/advise",
        json={"melody": melody, "speed_kmh": 60.0},
    )

    assert response.status_code == 200, response.text
    report = response.json()
    high_note = next(note for note in report["notes"] if note["event_id"] == "manual_high")
    assert high_note["status"] == "violation"
    assert high_note["repetition_distance_mm"] == pytest.approx(25.27, abs=0.02)
    assert report["suggested_semitone_shift"] == -3
    shifted_pitch_hz = 659.25 * 2 ** (-3 / 12)
    assert (60 / 3.6) / shifted_pitch_hz >= 0.030
    assert (60 / 3.6) / (659.25 * 2 ** (-2 / 12)) < 0.030
    assert report["suggested_speed_kmh"] is None
    assert "not a construction specification" in report["safety_notice"]


def test_advisor_reports_tolerance_warning_and_repetition_distance_scales_with_speed(
    client: TestClient,
) -> None:
    melody = _manual_melody()
    melody["events"][2]["pitch_hz"] = 540.0
    melody["events"][2]["midi_note"] = None
    at_60 = client.post("/api/advise", json={"melody": melody, "speed_kmh": 60.0})
    at_45 = client.post("/api/advise", json={"melody": melody, "speed_kmh": 45.0})

    assert at_60.status_code == 200, at_60.text
    assert at_45.status_code == 200, at_45.text
    report_60 = at_60.json()
    report_45 = at_45.json()
    c5_at_60 = next(note for note in report_60["notes"] if note["event_id"] == "manual_3")
    c5_at_45 = next(note for note in report_45["notes"] if note["event_id"] == "manual_3")
    assert c5_at_60["status"] == "warning"
    assert c5_at_60["repetition_distance_mm"] == pytest.approx(30.86, abs=0.02)
    assert c5_at_45["repetition_distance_mm"] / c5_at_60["repetition_distance_mm"] == pytest.approx(
        0.75,
        rel=1e-6,
    )


def test_advisor_flags_speed_outside_canonical_range(client: TestClient) -> None:
    response = client.post(
        "/api/advise",
        json={"melody": _manual_melody(), "speed_kmh": 61.0},
    )

    assert response.status_code == 200, response.text
    report = response.json()
    assert report["feasible"] is False
    assert "speed_in_range" in report["speed_violation"]


def test_advisor_is_read_only_for_inline_melody(client: TestClient, run_root: Path) -> None:
    response = client.post(
        "/api/advise",
        json={"melody": _manual_melody(), "speed_kmh": 60.0},
    )

    assert response.status_code == 200, response.text
    assert not run_root.exists()


def test_transpose_creates_fresh_unconfirmed_run_and_compile_requires_confirmation(
    client: TestClient, run_root: Path, tmp_path: Path
) -> None:
    audio = _write_tone(tmp_path / "transpose-source.wav")
    source = _transcribe(client, audio)
    source_run_id = str(source["run_id"])
    source_confirmation = client.post(
        "/api/melody/confirm",
        json={
            "run_id": source_run_id,
            "confirmer": "Reviewer A",
            "review_summary": "Reviewed before transposition",
        },
    )
    assert source_confirmation.status_code == 200, source_confirmation.text

    transposed_response = client.post(
        "/api/melody/transpose",
        json={"run_id": source_run_id, "semitones": -1},
    )
    assert transposed_response.status_code == 200, transposed_response.text
    transposed = transposed_response.json()
    transposed_run_id = str(transposed["run_id"])
    assert transposed_run_id != source_run_id
    assert transposed["status"] == "unconfirmed"
    original_event = source["candidate_melody"]["events"][0]
    transposed_event = transposed["candidate_melody"]["events"][0]
    assert transposed_event["pitch_hz"] == pytest.approx(
        original_event["pitch_hz"] * 2 ** (-1 / 12),
    )
    assert transposed_event["confidence"] == original_event["confidence"]
    assert transposed_event["voicing_flag"] == original_event["voicing_flag"]
    assert transposed_event["source"] == original_event["source"]
    transpose_steps = [
        step
        for step in transposed["candidate_melody"]["preprocessing_log"]
        if step["name"] == "transpose"
    ]
    assert len(transpose_steps) == 1
    assert transpose_steps[0]["details"]["semitones"] == -1
    assert transpose_steps[0]["details"]["factor"] == pytest.approx(2 ** (-1 / 12))

    transposed_run_dir = run_root / transposed_run_id
    assert (transposed_run_dir / "candidate_melody.json").is_file()
    assert (transposed_run_dir / "inspection.json").is_file()
    assert (transposed_run_dir / "source_audio.wav").is_file()
    assert not (transposed_run_dir / "confirmed_melody.json").exists()
    assert not (transposed_run_dir / "confirmation.json").exists()
    blocked_compile = client.post(
        "/api/compile",
        json={
            "run_id": transposed_run_id,
            "speed_kmh": 60.0,
            "width_mm": 24.0,
            "depth_mm": 4.0,
        },
    )
    assert blocked_compile.status_code == 409

    fresh_confirmation = client.post(
        "/api/melody/confirm",
        json={
            "run_id": transposed_run_id,
            "confirmer": "Reviewer B",
            "review_summary": "Reviewed the transposed candidate",
        },
    )
    assert fresh_confirmation.status_code == 200, fresh_confirmation.text
    compiled = _compile(client, transposed_run_id)
    assert compiled["source_kind"] == "transcribed"
    assert compiled["confirmed"] is True


@pytest.mark.parametrize(
    "semitones",
    [0, -25, 25, 1.5],
    ids=["zero", "below-limit", "above-limit", "fractional"],
)
def test_transpose_rejects_invalid_semitone_shifts(
    client: TestClient, semitones: int | float
) -> None:
    response = client.post(
        "/api/melody/transpose",
        json={"run_id": "0123456789abcdef", "semitones": semitones},
    )

    assert response.status_code == 422
