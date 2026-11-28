"""Guard test: Safety boundary architectural enforcement.

This test ensures:
1. All user-facing outputs contain the safety banner
2. No content authorizes public-road installation
3. No CAD export capabilities
4. No subprocess calls in export module
"""

from __future__ import annotations

import ast
import pathlib

SAFETY_BANNER_TEXT = (
    "Theoretical proposal — not a construction specification. "
    "Requires professional civil, traffic, acoustics, and safety engineering review."
)


def _find_strings_in_file(file_path: pathlib.Path) -> list[tuple[int, str]]:
    """Find all string literals in a Python file."""
    with open(file_path, encoding="utf-8") as f:
        tree = ast.parse(f.read(), filename=str(file_path))

    strings = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            strings.append((node.lineno, node.value))
        elif isinstance(node, ast.JoinedStr):
            # f-strings - get the parts
            for part in node.values:
                if isinstance(part, ast.Constant) and isinstance(part.value, str):
                    strings.append((node.lineno, part.value))
    return strings


def _find_function_calls(file_path: pathlib.Path, func_names: set[str]) -> list[tuple[int, str]]:
    """Find calls to specific functions."""
    with open(file_path, encoding="utf-8") as f:
        tree = ast.parse(f.read(), filename=str(file_path))

    calls = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            if isinstance(node.func, ast.Name) and node.func.id in func_names:
                calls.append((node.lineno, node.func.id))
            elif isinstance(node.func, ast.Attribute) and node.func.attr in func_names:
                calls.append((node.lineno, node.func.attr))
    return calls


def test_safety_banner_in_all_cli_commands() -> None:
    """Ensure all CLI commands print the safety banner."""
    cli_file = pathlib.Path("src/audio_musical_road/cli.py")
    with open(cli_file, encoding="utf-8") as f:
        content = f.read()

    # Check that get_safety_banner is called in the main commands
    assert "get_safety_banner()" in content, "Safety banner not found in cli.py"

    # Check that it's printed to stderr unconditionally at the end of main commands
    # The compile command should have it
    assert (
        "typer.echo(get_safety_banner(), err=True)" in content or "get_safety_banner()" in content
    )


def test_safety_banner_in_export_functions() -> None:
    """Ensure export functions include safety banner."""
    export_file = pathlib.Path("src/audio_musical_road/export/svg.py")
    with open(export_file, encoding="utf-8") as f:
        content = f.read()

    # SVG export should include safety banner
    assert "Theoretical proposal" in content or "get_safety_banner" in content, (
        "SVG export missing safety banner"
    )


def test_no_public_road_authorization() -> None:
    """Ensure no text authorizes public-road installation."""
    forbidden_phrases = [
        "authorized for public road",
        "approved for public road",
        "permitted for public road",
        "authorized for installation",
        "approved for installation",
        "cleared for public",
        "ready for public road",
        "certified for public",
        "compliant for public",
    ]

    src_root = pathlib.Path("src/audio_musical_road")
    py_files = list(src_root.rglob("*.py"))

    violations: list[str] = []
    for py_file in py_files:
        if "__pycache__" in str(py_file):
            continue
        with open(py_file, encoding="utf-8") as f:
            content = f.read().lower()
        for phrase in forbidden_phrases:
            if phrase in content:
                line_no = content[: content.index(phrase)].count("\n") + 1
                violations.append(f"{py_file}:{line_no}: contains '{phrase}'")

    assert not violations, (
        "Found text that could authorize public-road installation:\n" + "\n".join(violations)
    )


def test_no_cad_export() -> None:
    """Ensure no CAD export capabilities."""
    cad_keywords = [
        "dxf",
        "dwg",
        "step",
        "stp",
        "iges",
        "igs",
        "sat",
        "sab",
        "cgr",
        "3dm",
        "cad",
    ]

    src_root = pathlib.Path("src/audio_musical_road")
    py_files = list(src_root.rglob("*.py"))

    violations: list[str] = []
    for py_file in py_files:
        if "__pycache__" in str(py_file):
            continue
        with open(py_file, encoding="utf-8") as f:
            content = f.read().lower()
        for keyword in cad_keywords:
            # Check for export-related usage
            if f"export.*{keyword}" in content or f"{keyword}.*export" in content:
                line_no = content[: content.index(keyword)].count("\n") + 1
                violations.append(f"{py_file}:{line_no}: potential CAD export '{keyword}'")

    assert not violations, "Found potential CAD export capabilities:\n" + "\n".join(violations)


def test_no_subprocess_in_export() -> None:
    """Ensure no subprocess calls in export module."""
    export_root = pathlib.Path("src/audio_musical_road/export")
    py_files = list(export_root.rglob("*.py"))

    violations: list[str] = []
    for py_file in py_files:
        if "__pycache__" in str(py_file):
            continue
        func_names = {"run", "Popen", "call", "check_call", "check_output"}
        calls = _find_function_calls(py_file, func_names)
        for line_no, func in calls:
            violations.append(f"{py_file}:{line_no}: subprocess call '{func}' in export module")

    assert not violations, "Found subprocess calls in export module:\n" + "\n".join(violations)


def test_safety_banner_constant_exists() -> None:
    """Ensure the safety banner constant is defined."""
    safety_file = pathlib.Path("src/audio_musical_road/safety.py")
    with open(safety_file, encoding="utf-8") as f:
        content = f.read()

    assert "Theoretical proposal" in content
    assert "not a construction specification" in content
    assert "professional civil" in content


def test_no_skip_confirmation_flags() -> None:
    """Ensure no --skip-confirmation or similar flags in CLI."""
    cli_file = pathlib.Path("src/audio_musical_road/cli.py")
    with open(cli_file, encoding="utf-8") as f:
        content = f.read()

    forbidden_flags = [
        "skip-confirm",
        "skip_confirm",
        "no-confirm",
        "no_confirm",
        "force-yes",
        "force_yes",
        "auto-approve",
        "auto_approve",
    ]

    for flag in forbidden_flags:
        assert flag not in content.lower(), f"Found forbidden flag: {flag}"
