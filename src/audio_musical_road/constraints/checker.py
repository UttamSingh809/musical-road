from __future__ import annotations

from audio_musical_road.constraints.results import CheckerReport, RuleOutcome
from audio_musical_road.constraints.rules import RULES, DesignParameters
from audio_musical_road.geometry.layout import Layout
from audio_musical_road.melody.schemas import Melody


def check_layout(
    layout: Layout,
    params: DesignParameters,
    melody: Melody,
) -> CheckerReport:
    """Check all constraint rules against a layout.

    Args:
        layout: The compiled road layout.
        params: Design parameters for constraint checking.
        melody: The original melody (needed for some rules).

    Returns:
        CheckerReport containing outcomes for all rules in deterministic order.
    """
    outcomes: list[RuleOutcome] = []

    for rule_func in RULES:
        # Some rules need melody, others don't
        import inspect

        sig = inspect.signature(rule_func)
        if "melody" in sig.parameters:
            outcome = rule_func(layout, params, melody)
        else:
            outcome = rule_func(layout, params)
        outcomes.append(outcome)

    return CheckerReport(outcomes=tuple(outcomes))
