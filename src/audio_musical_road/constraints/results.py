from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum


class Severity(StrEnum):
    """Severity level of a constraint check result."""

    PASS = "pass"
    WARN = "warn"
    FAIL = "fail"


@dataclass(frozen=True)
class ConstraintResult:
    """Result of a single constraint check.

    Attributes:
        rule_name: Name of the rule that was checked.
        severity: Severity level (PASS, WARN, FAIL).
        message: Human-readable description of the result.
        offending_value: The value that violated the constraint (if applicable).
        limit: The threshold/limit that was violated (if applicable).
        source: Human-readable provenance string citing the rule's source.
    """

    rule_name: str
    severity: Severity
    message: str
    offending_value: float | None = None
    limit: float | None = None
    source: str = ""


@dataclass(frozen=True)
class RuleOutcome:
    """Outcome of a rule applied across all relevant layout elements.

    Attributes:
        rule_name: Name of the rule.
        results: Tuple of ConstraintResult, one per violating note/segment.
                 Empty tuple means the rule passed for all elements.
    """

    rule_name: str
    results: tuple[ConstraintResult, ...]


@dataclass(frozen=True)
class CheckerReport:
    """Aggregated report from checking all rules against a layout.

    Attributes:
        outcomes: Tuple of RuleOutcome, one per rule in deterministic order.
    """

    outcomes: tuple[RuleOutcome, ...]

    @property
    def hard_failures(self) -> tuple[ConstraintResult, ...]:
        """Return all ConstraintResult with Severity.FAIL."""
        failures: list[ConstraintResult] = []
        for outcome in self.outcomes:
            for result in outcome.results:
                if result.severity == Severity.FAIL:
                    failures.append(result)
        return tuple(failures)

    @property
    def warnings(self) -> tuple[ConstraintResult, ...]:
        """Return all ConstraintResult with Severity.WARN."""
        warns: list[ConstraintResult] = []
        for outcome in self.outcomes:
            for result in outcome.results:
                if result.severity == Severity.WARN:
                    warns.append(result)
        return tuple(warns)

    @property
    def passed(self) -> bool:
        """Return True if there are no hard failures (Severity.FAIL)."""
        return len(self.hard_failures) == 0
