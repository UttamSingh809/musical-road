"""CLI error formatting utilities."""

from __future__ import annotations

import sys
import traceback
from typing import Any

from audio_musical_road.errors import MusicalRoadError


def format_error(err: MusicalRoadError, verbose: bool = False) -> str:
    """Format a typed MusicalRoadError for CLI output.

    Args:
        err: The typed error to format.
        verbose: If True, include full traceback.

    Returns:
        Formatted error string.
    """
    lines = [
        f"Error: {err.__class__.__name__}",
        f"Message: {err}",
    ]

    # Add structured arguments if present
    if hasattr(err, "args") and err.args:
        # MusicalRoadError subclasses should have structured args
        args_dict = getattr(err, "structured_args", None)
        if args_dict:
            lines.append("Details:")
            for key, value in args_dict.items():
                lines.append(f"  {key}: {value}")

    # Add remedy if present
    if hasattr(err, "remedy") and err.remedy:
        lines.append(f"Remedy: {err.remedy}")

    if verbose:
        lines.append("")
        lines.append("Traceback:")
        tb = "".join(traceback.format_exception(type(err), err, err.__traceback__)).rstrip()
        lines.append(tb)

    return "\n".join(lines)


def format_unexpected(err: BaseException, verbose: bool = False) -> str:
    """Format an unexpected (untyped) error for CLI output.

    Args:
        err: The unexpected error.
        verbose: If True, include full traceback.

    Returns:
        Formatted error string.
    """
    lines = [
        "Error: UnexpectedError",
        f"Message: {err}",
        "Remedy: This is an unexpected bug. Please report it with the traceback below.",
    ]

    if verbose:
        lines.append("")
        lines.append("Traceback:")
        tb = "".join(traceback.format_exception(type(err), err, err.__traceback__)).rstrip()
        lines.append(tb)

    return "\n".join(lines)


def print_error(err: BaseException, verbose: bool = False, file: Any = None) -> int:
    """Print a formatted error and return the appropriate exit code.

    Args:
        err: The error to print.
        verbose: If True, include full traceback.
        file: Output stream (default: sys.stderr).

    Returns:
        Exit code: 1 for typed MusicalRoadError, 2 for unexpected errors.
    """
    if file is None:
        file = sys.stderr

    if isinstance(err, MusicalRoadError):
        formatted = format_error(err, verbose=verbose)
        print(formatted, file=file)
        return 1
    else:
        formatted = format_unexpected(err, verbose=verbose)
        print(formatted, file=file)
        return 2
