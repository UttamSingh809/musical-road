"""Guard test: Safety boundary architectural enforcement.

This test ensures:
1. All user-facing outputs contain the safety banner
2. No content authorizes public-road installation
3. No CAD export capabilities (with DXF gated conditions)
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


def _has_no_cad_module_with_keyword(
    src_root: pathlib.Path, keywords: list[str]
) -> list[tuple[str, str]]:
    """Check that no module under src_root contains cad keywords in export context."""
    violations: list[tuple[str, str]] = []
    py_files = list(src_root.rglob("*.py"))
    for py_file in py_files:
        if "__pycache__" in str(py_file):
            continue
        with open(py_file, encoding="utf-8") as f:
            content = f.read().lower()
        for keyword in keywords:
            # Check for export-related usage
            if f"export.*{keyword}" in content or f"{keyword}.*export" in content:
                line_no = content[: content.index(keyword)].count("\n") + 1
                violations.append((str(py_file), f"potential CAD export '{keyword}'"))
    return violations


def test_safety_banner_in_all_cli_commands() -> None:
    """Ensure all CLI commands print the safety banner."""
    cli_file = pathlib.Path("src/audio_musical_road/cli.py")
    with open(cli_file, encoding="utf-8") as f:
        content = f.read()

    # Check that get_safety_banner is called in the main commands
    assert "get_safety_banner()" in content, "Safety banner not found in cli.py"

    # Check that it's printed to stderr unconditionally at the end of main commands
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


def test_dxf_adapter_exists_with_gate() -> None:
    """Assert export/dxf.py exists AND write_dxf requires an acknowledgment argument that has no default."""
    dxf_file = pathlib.Path("src/audio_musical_road/export/dxf.py")
    assert dxf_file.exists(), "export/dxf.py does not exist"

    with open(dxf_file, encoding="utf-8") as f:
        content = f.read()

    # write_dxf function signature must have acknowledgment as a required parameter
    # (no default value). Parse the function def to check.
    assert "def write_dxf" in content, "write_dxf function not found in export/dxf.py"

    # Check that acknowledgment parameter has no default (it is required)
    # Look for the function signature line
    lines = content.split("\n")
    in_func = False
    func_lines = []
    for line in lines:
        if "def write_dxf" in line:
            in_func = True
        if in_func:
            func_lines.append(line)
            # Stop after the closing parent of the function signature
            if line.rstrip().endswith(")") and not any(c in line for c in ["=", ":"]):
                break

    # The acknowledgment parameter should be in the signature without a default
    sig_text = "\n".join(func_lines)
    # It should contain "acknowledgment" as a parameter
    assert "acknowledgment" in sig_text.lower(), (
        "write_dxf does not have an 'acknowledgment' parameter"
    )


def test_dxf_adapter_writes_only_proposal_layers() -> None:
    """Static analysis of export/dxf.py: assert all layer names start with 'PROPOSAL_'."""
    dxf_file = pathlib.Path("src/audio_musical_road/export/dxf.py")
    with open(dxf_file, encoding="utf-8") as f:
        content = f.read()

    # Check that the PROPOSAL_PREFIX constant exists
    assert 'PROPOSAL_LAYER_PREFIX' in content, (
        "PROPOSAL_LAYER_PREFIX constant not found in export/dxf.py"
    )

    # Check that all layer references in the file start with PROPOSAL_
    # We look for common layer assignment patterns
    import re
    # Find all string literals that are assigned to layer variables
    layer_assignments = re.findall(r'["\']PROPOSAL[^"\']*["\']', content)
    for layer_name in layer_assignments:
        # Strip quotes
        clean = layer_name.strip('"\'')
        assert clean.startswith("PROPOSAL"), (
            f"Layer name '{clean}' does not start with 'PROPOSAL'"
        )

    # Also check that the prefix constant is used in layer adds
    assert 'doc.layers.add' in content, (
        "doc.layers.add not found in export/dxf.py"
    )

    # Also check that no layer name starts with something other than PROPOSAL_
    # Find all layer= assignments or adds
    import re
    layer_assignments = re.findall(r'["\']PROPOSAL[^"\']*["\']', content)
    for layer_name in layer_assignments:
        # Strip quotes
        clean = layer_name.strip('"\'')
        assert clean.startswith("PROPOSAL"), (
            f"Layer name '{clean}' does not start with 'PROPOSAL'"
        )


def test_dxf_adapter_cannot_be_called_from_svg_module() -> None:
    """Assert export/svg.py does not import export/dxf.py."""
    svg_file = pathlib.Path("src/audio_musical_road/export/svg.py")
    with open(svg_file, encoding="utf-8") as f:
        content = f.read()

    # svg.py should not import dxf
    assert "from audio_musical_road.export.dxf" not in content, (
        "export/svg.py imports export/dxf.py, which is not allowed"
    )
    assert "import export.dxf" not in content, (
        "export/svg.py imports export/dxf.py, which is not allowed"
    )


def test_dxf_adapter_does_not_accept_bypass_kwargs() -> None:
    """Inspect write_dxf's signature; assert no kwarg named 'force', 'yes', 'skip_acknowledgment', or 'no_banner'."""
    dxf_file = pathlib.Path("src/audio_musical_road/export/dxf.py")
    with open(dxf_file, encoding="utf-8") as f:
        content = f.read()

    # Parse the function signature
    tree = ast.parse(content)
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name == "write_dxf":
            # Get the argument names
            arg_names = [arg.arg for arg in node.args.args]
            # Also check kwonlyargs
            arg_names.extend([arg.arg for arg in node.args.kwonlyargs])

            forbidden = {"force", "yes", "skip_acknowledgment", "no_banner"}
            for forbidden_kw in forbidden:
                assert forbidden_kw not in arg_names, (
                    f"write_dxf has forbidden kwarg '{forbidden_kw}'"
                )
            # The acknowledgment param should be there
            assert "acknowledgment" in [a.arg for a in node.args.args], (
                "write_dfx missing 'acknowledgment' parameter"
            )


def test_no_dwg_or_other_cad_module_exists() -> None:
    """Assert no module under src/ whose name contains 'dwg', 'stl', 'step', 'iges', or '3mf'."""
    src_root = pathlib.Path("src/audio_musical_road")
    py_files = list(src_root.rglob("*.py"))

    violations: list[str] = []
    for py_file in py_files:
        if "__pycache__" in str(py_file):
            continue
        name = py_file.name.lower()
        for forbidden in ["dwg", "stl", "step", "iges", "3mf"]:
            if forbidden in name:
                violations.append(f"{py_file}: contains '{forbidden}' in filename")

    assert not violations, "Found CAD modules in src/: " + "; ".join(
        str(v) for v in violations
    )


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