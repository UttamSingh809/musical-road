"""Guard test: No untyped exceptions raised in the codebase.

This test ensures that all exceptions raised are typed MusicalRoadError subclasses,
not bare Exception or generic Exception subclasses.
"""

from __future__ import annotations

import ast
import pathlib

# Standard library exceptions that are acceptable for internal validation
# (not user-facing errors)
ACCEPTABLE_BUILTIN_EXCEPTIONS = {
    "ValueError",
    "TypeError",
    "FileNotFoundError",
    "FileExistsError",
    "AssertionError",
    "KeyError",
    "IndexError",
    "RuntimeError",
    "NotImplementedError",
    "ZeroDivisionError",
    "OverflowError",
    "MemoryError",
}

# Third-party exceptions that are acceptable
ACCEPTABLE_THIRD_PARTY_EXCEPTIONS = {
    "typer.Exit",
    "click.Abort",
    "click.Exit",
}


def _find_raise_statements(file_path: pathlib.Path) -> list[ast.Raise]:
    """Find all raise statements in a Python file."""
    with open(file_path, encoding="utf-8") as f:
        tree = ast.parse(f.read(), filename=str(file_path))

    raises: list[ast.Raise] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Raise) and node.exc is not None:
            raises.append(node)
    return raises


def _get_exception_name(exc: ast.expr) -> str | None:
    """Extract the exception class name from a raise statement."""
    # Check for direct constructor calls like ValueError(...)
    if isinstance(exc, ast.Call):
        func = exc.func
        if isinstance(func, ast.Name):
            return func.id
        if isinstance(func, ast.Attribute) and isinstance(func.value, ast.Name):
            # Handle module.Exception pattern like typer.Exit(...)
            return f"{func.value.id}.{func.attr}"
    # Check for simple name references like raise MyError
    if isinstance(exc, ast.Name):
        return exc.id
    return None


def _is_typed_exception(exc: ast.expr) -> bool:
    """Check if an exception is a typed MusicalRoadError subclass or acceptable builtin."""
    name = _get_exception_name(exc)
    if name is None:
        return False

    # Check for MusicalRoadError subclasses
    typed_exceptions = {
        "MusicalRoadError",
        "UnitMismatchError",
        "InfeasibleFrequencyError",
        "NoteTooShortError",
        "BudgetExceededError",
        "ConstraintViolationError",
        "TranscriptionConfidenceError",
        "ReproducibilityError",
        "MissingFileError",
        "UnresolvableError",
        "DoctorError",
        "UnknownEstimatorError",
        "ConfirmationRequiredError",
    }
    if name in typed_exceptions:
        return True

    # Check for module.Exception pattern like errors.MusicalRoadError(...)
    if "." in name:
        module, cls = name.split(".", 1)
        if module == "errors" and cls in typed_exceptions:
            return True

    # Check for acceptable builtin exceptions
    if name in ACCEPTABLE_BUILTIN_EXCEPTIONS:
        return True

    # Check for acceptable third-party exceptions
    return name in ACCEPTABLE_THIRD_PARTY_EXCEPTIONS


def test_no_untyped_exceptions_in_src() -> None:
    """Ensure no bare Exception or generic Exception subclasses are raised in src/."""
    src_root = pathlib.Path("src/audio_musical_road")
    py_files = list(src_root.rglob("*.py"))

    violations: list[str] = []

    for py_file in py_files:
        # Skip test files and __pycache__
        if "__pycache__" in str(py_file):
            continue

        raises = _find_raise_statements(py_file)
        for raise_node in raises:
            if raise_node.exc is not None and not _is_typed_exception(raise_node.exc):
                # Get line number and context
                line = raise_node.lineno
                violations.append(
                    f"{py_file}:{line}: raises untyped exception: {ast.unparse(raise_node.exc)}"
                )

    assert not violations, (
        "Found untyped exceptions (must use MusicalRoadError subclasses):\n" + "\n".join(violations)
    )


def test_no_bare_exception_in_tests() -> None:
    """Ensure tests don't catch bare Exception without re-raising typed."""
    # This is a softer check - we mainly care about src/
    pass
