from __future__ import annotations

"""Audio ingestion module.

This module provides deterministic audio decoding, resampling, and inspection.
Same input bytes → same samples → same inspection report.

Non-determinism boundary: This module is deterministic. Transcription
modules (transcribe/*) are NOT deterministic across librosa/numpy versions.
"""
