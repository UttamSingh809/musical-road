from __future__ import annotations

from audio_musical_road.transcribe.estimators.base import Estimator

"""Estimator registry for pitch transcription.

This module provides named estimator lookup. Adding a new estimator
requires following the `.claude/skills/add-pitch-algorithm` procedure.
"""

_ESTIMATORS: dict[str, Estimator] = {}


def register_estimator(name: str, estimator: Estimator) -> None:
    """Register an estimator by name.

    Args:
        name: Unique estimator name (e.g., "pyin").
        estimator: Estimator instance implementing the Estimator protocol.
    """
    if name in _ESTIMATORS:
        raise ValueError(f"Estimator '{name}' already registered")
    _ESTIMATORS[name] = estimator


def get_estimator(name: str) -> Estimator:
    """Get an estimator by name.

    Args:
        name: Estimator name.

    Returns:
        Registered estimator instance.

    Raises:
        ValueError: If estimator name is not registered.
    """
    if name not in _ESTIMATORS:
        available = ", ".join(sorted(_ESTIMATORS.keys()))
        raise ValueError(f"Unknown estimator: {name}; available: {available}")
    return _ESTIMATORS[name]


def list_estimators() -> list[str]:
    """List all registered estimator names."""
    return sorted(_ESTIMATORS.keys())
