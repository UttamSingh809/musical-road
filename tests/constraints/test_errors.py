from __future__ import annotations

import audio_musical_road.errors as errors

"""
Tests for the errors module.

Constraint failures are surfaced as RuleOutcome objects by the CLI,
not as exceptions. This reverse-lock test ensures that no
constraint-specific exception classes are added to errors.py.
Future milestones must not reintroduce the pattern of having
exception classes like SpeedInRangeError, DepthInRangeError, etc.
"""


class TestErrorsNoConstraintSpecificClasses:
    """Reverse-lock: constraint violations use RuleOutcome, not exceptions."""

    def test_no_speed_in_range_error(self) -> None:
        assert not hasattr(errors, "SpeedInRangeError"), (
            "SpeedInRangeError must not exist; use RuleOutcome from checker"
        )

    def test_no_depth_in_range_error(self) -> None:
        assert not hasattr(errors, "DepthInRangeError"), (
            "DepthInRangeError must not exist; use RuleOutcome from checker"
        )

    def test_no_width_minimum_error(self) -> None:
        assert not hasattr(errors, "WidthMinimumError"), (
            "WidthMinimumError must not exist; use RuleOutcome from checker"
        )

    def test_no_repetition_distance_error(self) -> None:
        assert not hasattr(errors, "RepetitionDistanceError"), (
            "RepetitionDistanceError must not exist; use RuleOutcome from checker"
        )

    def test_no_road_budget_error(self) -> None:
        assert not hasattr(errors, "RoadBudgetError"), (
            "RoadBudgetError must not exist; use RuleOutcome from checker"
        )
