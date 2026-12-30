"""Transcription pipeline.

Importing this package registers the pYIN estimator, so
``get_estimator("pyin")`` works after importing this module.
"""

from importlib import import_module

from audio_musical_road.transcribe.pipeline import CandidateMelody, transcribe_audio

import_module("audio_musical_road.transcribe.estimators.pyin")

__all__ = ["CandidateMelody", "transcribe_audio"]
