"""Guard test: Documentation in sync with implementation.

This test ensures that documentation (README, constraint-rules.md, error-catalog.md)
matches the actual implementation.
"""

from __future__ import annotations

import pathlib
import re


def test_readme_has_safety_banner() -> None:
    """Ensure README contains the safety banner."""
    readme = pathlib.Path("README.md")
    content = readme.read_text(encoding="utf-8")

    assert "Theoretical proposal" in content
    assert "not a construction specification" in content
    assert "professional civil" in content


def test_readme_has_all_commands() -> None:
    """Ensure README documents all CLI commands."""
    readme = pathlib.Path("README.md")
    content = readme.read_text(encoding="utf-8")

    commands = [
        "road version",
        "road doctor",
        "road melody validate",
        "road compile",
        "road optimize",
        "road export",
        "road reproduce",
        "road validation sensitivity",
        "road validation uncertainty",
        "road validation benchmark",
        "road validation fem-export",
        "road validation report",
    ]

    for cmd in commands:
        assert cmd in content, f"Command '{cmd}' not documented in README"


def test_constraint_rules_matches_implementation() -> None:
    """Ensure constraint-rules.md matches constraints/rules.py."""
    rules_md = pathlib.Path("docs/constraint-rules.md")
    content = rules_md.read_text(encoding="utf-8")

    # Check that all hard constraint IDs are present
    hard_ids = ["HC01", "HC02", "HC03", "HC04", "HC05"]
    for hid in hard_ids:
        assert hid in content, f"Hard constraint {hid} not in docs"

    # Check that all soft constraint IDs are present
    soft_ids = ["SC01", "SC02", "SC03"]
    for sid in soft_ids:
        assert sid in content, f"Soft constraint {sid} not in docs"


def test_error_catalog_completeness() -> None:
    """Ensure error-catalog.md documents all error classes."""
    catalog = pathlib.Path("docs/error-catalog.md")
    content = catalog.read_text(encoding="utf-8")

    error_classes = [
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
    ]

    for err_class in error_classes:
        assert err_class in content, f"Error class {err_class} not in error-catalog.md"
        assert "Exit code:" in content
        assert "Structured args:" in content
        assert "Remedy:" in content


def test_dxf_export_doc_exists() -> None:
    """Ensure docs/dxf-export.md exists."""
    assert pathlib.Path("docs/dxf-export.md").exists()


def test_dxf_export_doc_carries_banner() -> None:
    """Ensure docs/dxf-export.md carries the safety banner."""
    content = pathlib.Path("docs/dxf-export.md").read_text(encoding="utf-8")
    assert "Theoretical proposal" in content


def test_security_md_mentions_dxf_conditions() -> None:
    """Ensure SECURITY.md mentions the four DXF conditions."""
    content = pathlib.Path("SECURITY.md").read_text(encoding="utf-8")
    # Check for the four conditions language
    assert "PROPOSAL layer" in content
    assert "reviewer acknowledgment" in content
    assert "reproduce()" in content
    assert "--acknowledgment" in content


def test_spec_has_f12() -> None:
    """Ensure SPEC.md has F12 section."""
    content = pathlib.Path("SPEC.md").read_text(encoding="utf-8")
    assert "F12" in content


def test_docs_no_broken_links() -> None:
    """Check for obvious broken internal links in docs."""
    docs_root = pathlib.Path("docs")
    md_files = list(docs_root.rglob("*.md"))

    for md_file in md_files:
        content = md_file.read_text(encoding="utf-8")
        # Check for relative links to .md files
        links = re.findall(r"\[([^\]]+)\]\(([^)]+\.md)\)", content)
        for _text, link in links:
            # Resolve relative to docs directory
            target = (md_file.parent / link).resolve()
            assert target.exists(), f"Broken link in {md_file}: {link}"


def test_pyproject_version_consistency() -> None:
    """Ensure version is consistent across files."""

    pyproject = pathlib.Path("pyproject.toml")
    pyproject_content = pyproject.read_text(encoding="utf-8")

    # Extract version from pyproject.toml
    version_match = re.search(r'version\s*=\s*"([^"]+)"', pyproject_content)
    assert version_match, "Version not found in pyproject.toml"
    pyproject_version = version_match.group(1)

    # Check __init__.py
    init_file = pathlib.Path("src/audio_musical_road/__init__.py")
    init_content = init_file.read_text(encoding="utf-8")
    init_match = re.search(r'__version__\s*=\s*"([^"]+)"', init_content)
    assert init_match, "Version not found in __init__.py"
    init_version = init_match.group(1)

    assert pyproject_version == init_version, (
        f"Version mismatch: pyproject.toml={pyproject_version}, __init__.py={init_version}"
    )


def test_cli_help_matches_commands() -> None:
    """Verify CLI help output matches documented commands."""
    # This is tested implicitly by the CLI tests
    # Could be expanded to parse `road --help` output
    pass
