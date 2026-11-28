from __future__ import annotations

import tempfile
from pathlib import Path

import numpy as np
import pytest
import soundfile as sf

from audio_musical_road.melody.schemas import Melody, MusicalEvent
from audio_musical_road.project.schemas import ProjectFile, load_project, save_project


class TestProjectFile:
    @pytest.fixture
    def audio_path(self) -> Path:
        """Create a test audio file."""
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
            path = Path(f.name)
        sr = 44100
        duration = 1.0
        t = np.arange(int(sr * duration)) / sr
        samples = (0.9 * np.sin(2 * np.pi * 440 * t)).astype(np.float32)
        sf.write(str(path), samples, sr)
        yield path
        path.unlink()

    def test_create_project_and_add_audio(self, audio_path: Path) -> None:
        """Test creating a project and adding audio source."""
        project = ProjectFile(title="Test Project")
        audio_id = project.add_audio_source(audio_path)

        assert audio_id in project.audio_sources
        source = project.audio_sources[audio_id]
        assert source.sample_rate_hz == 44100
        assert source.channels == 1
        assert source.duration_s == pytest.approx(1.0, rel=0.01)
        assert source.sha256  # Non-empty hash

    def test_add_audio_source_creates_unique_ids(self, audio_path: Path) -> None:
        """Test that adding the same audio twice creates different IDs."""
        project = ProjectFile()
        id1 = project.add_audio_source(audio_path)
        id2 = project.add_audio_source(audio_path)

        assert id1 != id2
        assert len(project.audio_sources) == 2

    def test_add_transcription_session(self, audio_path: Path) -> None:
        """Test adding a transcription session."""
        project = ProjectFile()
        audio_id = project.add_audio_source(audio_path)

        events = [
            MusicalEvent(
                id="tr_0000",
                source="transcribed",
                pitch_hz=440.0,
                midi_note=69,
                start_time_s=0.0,
                duration_s=1.0,
                confidence=0.9,
                voicing_flag=True,
                edited_by_user=False,
            )
        ]

        session = project.add_transcription_session(
            audio_source_id=audio_id,
            estimator_name="pyin",
            estimator_version="0.10.0",
            parameters={"fmin_hz": 65.0, "fmax_hz": 2093.0},
            events=events,
            unvoiced_frame_count=10,
            short_note_rejection_count=0,
        )

        assert session.id in project.transcription_sessions
        assert session.estimator_name == "pyin"
        assert len(session.events) == 1

    def test_add_transcription_session_invalid_audio_id(self) -> None:
        """Test that adding session with invalid audio_id raises error."""
        project = ProjectFile()
        events = []

        with pytest.raises(ValueError, match="Unknown audio_source_id"):
            project.add_transcription_session(
                audio_source_id="aud_nonexistent",
                estimator_name="pyin",
                estimator_version="0.10.0",
                parameters={},
                events=events,
                unvoiced_frame_count=0,
                short_note_rejection_count=0,
            )

    def test_set_melody(self) -> None:
        """Test setting the working melody."""
        project = ProjectFile()
        melody = Melody(
            melody_id="mel_0001",
            source="manual",
            events=[
                MusicalEvent(
                    id="evt_0000",
                    source="manual",
                    pitch_hz=440.0,
                    midi_note=69,
                    start_time_s=0.0,
                    duration_s=1.0,
                    confidence=1.0,
                    voicing_flag=True,
                    edited_by_user=True,
                )
            ],
        )

        project.set_melody(melody)
        assert project.melody is not None
        assert len(project.melody.events) == 1
        assert project.melody.events[0].source == "manual"

    def test_save_and_load_roundtrip(self, audio_path: Path) -> None:
        """Test saving and loading a project file."""
        with tempfile.NamedTemporaryFile(suffix=".json", delete=False) as f:
            path = Path(f.name)

        try:
            project = ProjectFile(title="Test Project", description="A test")
            audio_id = project.add_audio_source(audio_path)

            events = [
                MusicalEvent(
                    id="tr_0000",
                    source="transcribed",
                    pitch_hz=440.0,
                    midi_note=69,
                    start_time_s=0.0,
                    duration_s=1.0,
                    confidence=0.9,
                    voicing_flag=True,
                    edited_by_user=False,
                )
            ]

            project.add_transcription_session(
                audio_source_id=audio_id,
                estimator_name="pyin",
                estimator_version="0.10.0",
                parameters={"fmin_hz": 65.0},
                events=events,
                unvoiced_frame_count=5,
                short_note_rejection_count=0,
            )

            project.set_melody(
                Melody(
                    melody_id="mel_0001",
                    source="transcribed",
                    events=events,
                )
            )

            save_project(project, path)

            loaded = load_project(path)

            assert loaded.title == "Test Project"
            assert loaded.description == "A test"
            assert len(loaded.audio_sources) == 1
            assert len(loaded.transcription_sessions) == 1
            assert loaded.melody is not None
            assert len(loaded.melody.events) == 1

        finally:
            path.unlink()

    def test_verify_audio_hashes(self, audio_path: Path) -> None:
        """Test verifying audio file hashes."""
        project = ProjectFile()
        audio_id = project.add_audio_source(audio_path)

        results = project.verify_audio_hashes()
        assert results[audio_id] is True

    def test_verify_audio_hashes_detects_changes(self, audio_path: Path) -> None:
        """Test that hash verification detects file changes."""
        project = ProjectFile()
        audio_id = project.add_audio_source(audio_path)

        # Modify the audio file
        samples = np.sin(2 * np.pi * 880 * np.arange(44100) / 44100).astype(np.float32)
        sf.write(str(audio_path), samples, 44100)

        results = project.verify_audio_hashes()
        assert results[audio_id] is False

    def test_project_schema_version(self) -> None:
        """Test that project has schema_version."""
        project = ProjectFile()
        assert project.schema_version == 1

    def test_project_has_pipeline_version(self) -> None:
        """Test that project has pipeline_version."""
        project = ProjectFile()
        assert project.pipeline_version == "0.1.0"

    def test_project_id_is_generated(self) -> None:
        """Test that project_id is generated on creation."""
        project = ProjectFile()
        assert project.project_id.startswith("proj_")
        assert len(project.project_id) > 10

    def test_created_and_modified_timestamps(self) -> None:
        """Test that timestamps are set."""
        project = ProjectFile()
        assert project.created_utc.endswith("Z")
        assert project.modified_utc.endswith("Z")

    def test_modified_updated_on_melody_change(self) -> None:
        """Test that modified_utc updates when melody is set."""
        project = ProjectFile()
        original_modified = project.modified_utc

        import time

        time.sleep(0.01)

        project.set_melody(
            Melody(
                melody_id="mel_0001",
                source="manual",
                events=[
                    MusicalEvent(
                        id="evt_0000",
                        source="manual",
                        pitch_hz=440.0,
                        midi_note=69,
                        start_time_s=0.0,
                        duration_s=1.0,
                        confidence=1.0,
                        voicing_flag=True,
                        edited_by_user=True,
                    )
                ],
            )
        )

        assert project.modified_utc != original_modified


def test_load_project_function() -> None:
    """Test the load_project convenience function."""
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
        audio_path = Path(f.name)
    sr = 44100
    duration = 1.0
    t = np.arange(int(sr * duration)) / sr
    samples = (0.9 * np.sin(2 * np.pi * 440 * t)).astype(np.float32)
    sf.write(str(audio_path), samples, sr)

    with tempfile.NamedTemporaryFile(suffix=".json", delete=False) as f:
        path = Path(f.name)

    try:
        project = ProjectFile(title="Test")
        project.add_audio_source(audio_path)
        save_project(project, path)

        loaded = load_project(path)
        assert loaded.title == "Test"
        assert len(loaded.audio_sources) == 1

    finally:
        path.unlink()
        audio_path.unlink()
