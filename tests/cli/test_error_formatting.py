"""Tests for CLI error formatting."""

from __future__ import annotations

from audio_musical_road.cli_format import format_error, format_unexpected, print_error
from audio_musical_road.errors import (
    InfeasibleFrequencyError,
    NoteTooShortError,
    UnitMismatchError,
)


def test_format_error_typed() -> None:
    """Test formatting a typed MusicalRoadError."""
    err = InfeasibleFrequencyError(frequency_hz=1000.0, speed_m_s=10.0, width_m=0.005)
    formatted = format_error(err)

    assert "Error: InfeasibleFrequencyError" in formatted
    assert "Infeasible frequency" in formatted
    assert "Remedy:" in formatted
    assert "Increase vehicle speed" in formatted


def test_format_error_with_structured_args() -> None:
    """Test that structured args are included."""
    err = UnitMismatchError("speed", "m/s", "km/h")
    formatted = format_error(err)

    assert "Error: UnitMismatchError" in formatted
    assert "Details:" in formatted
    assert "quantity: speed" in formatted
    assert "expected_unit: m/s" in formatted
    assert "got_unit: km/h" in formatted


def test_format_error_verbose() -> None:
    """Test verbose formatting includes traceback."""
    err = NoteTooShortError("note1", 0.1, 0.5, 1.0)
    formatted = format_error(err, verbose=True)

    assert "Traceback:" in formatted


def test_format_unexpected() -> None:
    """Test formatting an unexpected error."""
    err = ValueError("something went wrong")
    formatted = format_unexpected(err)

    assert "Error: UnexpectedError" in formatted
    assert "something went wrong" in formatted
    assert "unexpected bug" in formatted.lower()


def test_format_unexpected_verbose() -> None:
    """Test verbose formatting for unexpected error."""
    err = RuntimeError("boom")
    formatted = format_unexpected(err, verbose=True)

    assert "Traceback:" in formatted


def test_print_error_typed(capsys) -> None:
    """Test print_error returns correct exit code for typed error."""
    err = InfeasibleFrequencyError(frequency_hz=1000.0, speed_m_s=10.0, width_m=0.005)
    exit_code = print_error(err)

    assert exit_code == 1
    captured = capsys.readouterr()
    assert "Error: InfeasibleFrequencyError" in captured.err
    assert "Remedy:" in captured.err


def test_print_error_untyped(capsys) -> None:
    """Test print_error returns correct exit code for untyped error."""
    err = ValueError("bad value")
    exit_code = print_error(err)

    assert exit_code == 2
    captured = capsys.readouterr()
    assert "Error: UnexpectedError" in captured.err


def test_all_errors_have_remedy() -> None:
    """Ensure all error classes have a remedy property."""
    from audio_musical_road.errors import (
        BudgetExceededError,
        ConstraintViolationError,
        DoctorError,
        InfeasibleFrequencyError,
        MissingFileError,
        NoteTooShortError,
        ReproducibilityError,
        TranscriptionConfidenceError,
        UnitMismatchError,
        UnknownEstimatorError,
        UnresolvableError,
    )

    error_classes = [
        UnitMismatchError,
        InfeasibleFrequencyError,
        NoteTooShortError,
        BudgetExceededError,
        ConstraintViolationError,
        TranscriptionConfidenceError,
        ReproducibilityError,
        MissingFileError,
        UnresolvableError,
        DoctorError,
        UnknownEstimatorError,
    ]

    for cls in error_classes:
        # Create instance with minimal args
        if cls == UnitMismatchError:
            err = cls("test", "m", "km")
        elif cls == InfeasibleFrequencyError:
            err = cls(100.0, 10.0, 0.01)
        elif cls == NoteTooShortError:
            err = cls("n1", 0.1, 0.5, 1.0)
        elif cls == BudgetExceededError:
            err = cls(100.0, 50.0)
        elif cls == ConstraintViolationError:
            err = cls("rule", 1.0, 0.5)
        elif cls == TranscriptionConfidenceError:
            err = cls("e1", 0.5, 0.8)
        elif cls == ReproducibilityError:
            err = cls("file", "abc", "def")
        elif cls == MissingFileError:
            from pathlib import Path

            err = cls(Path("test.txt"))
        elif cls == UnresolvableError:
            err = cls("reason")
        elif cls == DoctorError:
            err = cls("check", "message")
        elif cls == UnknownEstimatorError:
            err = cls("unknown", ["a", "b"])
        else:
            continue

        assert hasattr(err, "remedy"), f"{cls.__name__} missing remedy property"
        assert err.remedy is not None, f"{cls.__name__} remedy is None"
        assert len(err.remedy) > 0, f"{cls.__name__} remedy is empty"


def test_all_errors_have_structured_args() -> None:
    """Ensure all error classes have structured_args property."""
    from audio_musical_road.errors import (
        BudgetExceededError,
        ConstraintViolationError,
        DoctorError,
        InfeasibleFrequencyError,
        MissingFileError,
        NoteTooShortError,
        ReproducibilityError,
        TranscriptionConfidenceError,
        UnitMismatchError,
        UnknownEstimatorError,
        UnresolvableError,
    )

    error_classes = [
        UnitMismatchError,
        InfeasibleFrequencyError,
        NoteTooShortError,
        BudgetExceededError,
        ConstraintViolationError,
        TranscriptionConfidenceError,
        ReproducibilityError,
        MissingFileError,
        UnresolvableError,
        DoctorError,
        UnknownEstimatorError,
    ]

    for cls in error_classes:
        if cls == UnitMismatchError:
            err = cls("test", "m", "km")
        elif cls == InfeasibleFrequencyError:
            err = cls(100.0, 10.0, 0.01)
        elif cls == NoteTooShortError:
            err = cls("n1", 0.1, 0.5, 1.0)
        elif cls == BudgetExceededError:
            err = cls(100.0, 50.0)
        elif cls == ConstraintViolationError:
            err = cls("rule", 1.0, 0.5)
        elif cls == TranscriptionConfidenceError:
            err = cls("e1", 0.5, 0.8)
        elif cls == ReproducibilityError:
            err = cls("file", "abc", "def")
        elif cls == MissingFileError:
            from pathlib import Path

            err = cls(Path("test.txt"))
        elif cls == UnresolvableError:
            err = cls("reason")
        elif cls == DoctorError:
            err = cls("check", "message")
        elif cls == UnknownEstimatorError:
            err = cls("unknown", ["a", "b"])
        else:
            continue

        assert hasattr(err, "structured_args"), f"{cls.__name__} missing structured_args"
        args = err.structured_args
        assert isinstance(args, dict), f"{cls.__name__} structured_args not a dict"
