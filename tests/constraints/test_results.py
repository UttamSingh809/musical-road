from __future__ import annotations

import pytest

from audio_musical_road.constraints.results import (
    CheckerReport,
    ConstraintResult,
    RuleOutcome,
    Severity,
)


def test_severity_enum_values() -> None:
    """Test that Severity enum has expected values."""
    assert Severity.PASS == "pass"
    assert Severity.WARN == "warn"
    assert Severity.FAIL == "fail"


def test_constraint_result_is_frozen() -> None:
    """Test that ConstraintResult is frozen (immutable)."""
    from dataclasses import FrozenInstanceError, is_dataclass

    assert is_dataclass(ConstraintResult)

    result = ConstraintResult(
        rule_name="test_rule",
        severity=Severity.FAIL,
        message="test message",
        offending_value=1.0,
        limit=0.5,
        source="test source",
    )

    with pytest.raises(FrozenInstanceError):
        result.rule_name = "modified"


def test_checker_report_hard_failures_filters_correctly() -> None:
    """Test that CheckerReport.hard_failures filters only FAIL severity."""
    result_pass = ConstraintResult(
        rule_name="rule_pass",
        severity=Severity.PASS,
        message="passed",
        source="test",
    )
    result_warn = ConstraintResult(
        rule_name="rule_warn",
        severity=Severity.WARN,
        message="warning",
        source="test",
    )
    result_fail = ConstraintResult(
        rule_name="rule_fail",
        severity=Severity.FAIL,
        message="failed",
        offending_value=1.0,
        limit=0.5,
        source="test",
    )

    outcome = RuleOutcome(
        rule_name="test_rule",
        results=(result_pass, result_warn, result_fail),
    )

    report = CheckerReport(outcomes=(outcome,))

    hard_failures = report.hard_failures
    assert len(hard_failures) == 1
    assert hard_failures[0].rule_name == "rule_fail"


def test_checker_report_passed_true_when_no_hard() -> None:
    """Test that CheckerReport.passed is True when no hard failures."""
    result_pass = ConstraintResult(
        rule_name="rule_pass",
        severity=Severity.PASS,
        message="passed",
        source="test",
    )
    result_warn = ConstraintResult(
        rule_name="rule_warn",
        severity=Severity.WARN,
        message="warning",
        source="test",
    )

    outcome = RuleOutcome(
        rule_name="test_rule",
        results=(result_pass, result_warn),
    )

    report = CheckerReport(outcomes=(outcome,))
    assert report.passed is True


def test_checker_report_passed_false_when_hard() -> None:
    """Test that CheckerReport.passed is False when hard failures exist."""
    result_fail = ConstraintResult(
        rule_name="rule_fail",
        severity=Severity.FAIL,
        message="failed",
        offending_value=1.0,
        limit=0.5,
        source="test",
    )

    outcome = RuleOutcome(
        rule_name="test_rule",
        results=(result_fail,),
    )

    report = CheckerReport(outcomes=(outcome,))
    assert report.passed is False


def test_checker_report_warnings_property() -> None:
    """Test that CheckerReport.warnings returns only WARN severity."""
    result_pass = ConstraintResult(
        rule_name="rule_pass",
        severity=Severity.PASS,
        message="passed",
        source="test",
    )
    result_warn1 = ConstraintResult(
        rule_name="rule_warn1",
        severity=Severity.WARN,
        message="warning 1",
        source="test",
    )
    result_warn2 = ConstraintResult(
        rule_name="rule_warn2",
        severity=Severity.WARN,
        message="warning 2",
        source="test",
    )
    result_fail = ConstraintResult(
        rule_name="rule_fail",
        severity=Severity.FAIL,
        message="failed",
        offending_value=1.0,
        limit=0.5,
        source="test",
    )

    outcome = RuleOutcome(
        rule_name="test_rule",
        results=(result_pass, result_warn1, result_warn2, result_fail),
    )

    report = CheckerReport(outcomes=(outcome,))

    warnings = report.warnings
    assert len(warnings) == 2
    assert all(w.severity == Severity.WARN for w in warnings)


def test_constraint_result_defaults() -> None:
    """Test ConstraintResult with default optional fields."""
    result = ConstraintResult(
        rule_name="test_rule",
        severity=Severity.PASS,
        message="passed",
        source="test",
    )
    assert result.offending_value is None
    assert result.limit is None


def test_rule_outcome_is_frozen() -> None:
    """Test that RuleOutcome is frozen."""
    from dataclasses import FrozenInstanceError

    outcome = RuleOutcome(
        rule_name="test_rule",
        results=(),
    )

    with pytest.raises(FrozenInstanceError):
        outcome.rule_name = "modified"


def test_checker_report_is_frozen() -> None:
    """Test that CheckerReport is frozen."""
    from dataclasses import FrozenInstanceError

    report = CheckerReport(outcomes=())

    with pytest.raises(FrozenInstanceError):
        report.outcomes = ()
