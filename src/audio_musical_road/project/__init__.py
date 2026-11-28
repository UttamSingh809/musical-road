from __future__ import annotations

from audio_musical_road.project.schemas import (
    AudioSource,
    ProjectFile,
    TranscriptionSession,
    load_project,
    save_project,
)

"""Project management module for the musical road compiler.

This module provides project persistence with full provenance tracking.
"""

__all__ = [
    "AudioSource",
    "ProjectFile",
    "TranscriptionSession",
    "load_project",
    "save_project",
]
