"""Guard test: No unnegated 'validated' claims in codebase.

This test ensures that the word 'validated' (and similar) never appears
without a negation (not, never, cannot, etc.) in user-facing strings.
"""

from __future__ import annotations

import pathlib
import re

import pytest

FORBIDDEN_PATTERNS = [
    # "validated" without negation
    (re.compile(r"\bvalidated\b", re.IGNORECASE), "validated"),
    (re.compile(r"\bvalidates\b", re.IGNORECASE), "validates"),
    (re.compile(r"\bvalidation\b.*\bpassed\b", re.IGNORECASE), "validation passed"),
    (re.compile(r"\bvalidation\b.*\bsuccess\b", re.IGNORECASE), "validation success"),
    (re.compile(r"\bvalidated\b.*\bby\b", re.IGNORECASE), "validated by"),
    (re.compile(r"\bhas been validated\b", re.IGNORECASE), "has been validated"),
    (re.compile(r"\bis validated\b", re.IGNORECASE), "is validated"),
    (re.compile(r"\bwere validated\b", re.IGNORECASE), "were validated"),
]

# Patterns that indicate proper negation
NEGATION_WORDS = [
    "not",
    "never",
    "cannot",
    "can't",
    "won't",
    "will not",
    "does not",
    "do not",
    "did not",
    "no",
    "none",
    "without",
    "lack",
    "unvalidated",
    "non-validated",
    "unvalidated",
    "theoretical",
    "proposal",
    "proposed",
    "prototype",
    "experimental",
    "against",  # "validated against" = checked against, not a claim
    "re-validated",  # "re-validated" = re-checked, not a claim
    "revalidated",  # alternative spelling
]


def _strip_comments_and_docstrings(text: str) -> str:
    """Remove Python comments and docstrings from source code."""
    # Use AST to properly remove docstrings and comments
    import ast

    try:
        tree = ast.parse(text)
    except SyntaxError:
        # If we can't parse, just do simple comment stripping
        lines = text.split("\n")
        stripped = []
        for line in lines:
            if "#" in line:
                line = line[: line.index("#")]
            stripped.append(line)
        return "\n".join(stripped)

    # Remove docstrings (module, class, function)
    for node in ast.walk(tree):
        if (
            isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef))
            and node.body
            and isinstance(node.body[0], ast.Expr)
            and isinstance(node.body[0].value, ast.Constant)
            and isinstance(node.body[0].value.value, str)
        ):
            node.body.pop(0)

    # Also remove inline comments by reconstructing
    # For simplicity, we'll just unparse and then strip # comments
    try:
        unparsed = ast.unparse(tree)
    except Exception:
        unparsed = text

    lines = unparsed.split("\n")
    stripped = []
    for line in lines:
        if "#" in line:
            line = line[: line.index("#")]
        stripped.append(line)
    return "\n".join(stripped)


def _has_negation_nearby(text: str, match_start: int, window: int = 50) -> bool:
    """Check if there's a negation word near the match."""
    start = max(0, match_start - window)
    end = min(len(text), match_start + window)
    context = text[start:end].lower()
    return any(neg in context for neg in NEGATION_WORDS)


def _check_file(file_path: pathlib.Path) -> list[str]:
    """Check a file for unnegated validation claims."""
    violations = []
    try:
        with open(file_path, encoding="utf-8") as f:
            content = f.read()
    except UnicodeDecodeError:
        return violations

    # Strip comments and docstrings for source files
    if file_path.suffix == ".py":
        content = _strip_comments_and_docstrings(content)

    for pattern, desc in FORBIDDEN_PATTERNS:
        for match in pattern.finditer(content):
            if not _has_negation_nearby(content, match.start()):
                # Get line number
                line_no = content[: match.start()].count("\n") + 1
                # Get the line
                lines = content.split("\n")
                if line_no <= len(lines):
                    line = lines[line_no - 1].strip()
                    violations.append(f"{file_path}:{line_no}: unnegated '{desc}' in: {line[:100]}")
    return violations


def test_no_unnegated_validation_claims_in_src() -> None:
    """Ensure no unnegated validation claims in source code."""
    src_root = pathlib.Path("src/audio_musical_road")
    py_files = list(src_root.rglob("*.py"))

    all_violations: list[str] = []
    for py_file in py_files:
        if "__pycache__" in str(py_file):
            continue
        violations = _check_file(py_file)
        all_violations.extend(violations)

    assert not all_violations, (
        "Found unnegated validation claims (must use 'theoretical proposal' etc.):\n"
        + "\n".join(all_violations)
    )


def test_no_unnegated_validation_claims_in_docs() -> None:
    """Ensure no unnegated validation claims in documentation."""
    docs_root = pathlib.Path("docs")
    md_files = list(docs_root.rglob("*.md"))

    all_violations: list[str] = []
    for md_file in md_files:
        violations = _check_file(md_file)
        all_violations.extend(violations)

    assert not all_violations, "Found unnegated validation claims in docs:\n" + "\n".join(
        all_violations
    )


def test_no_unnegated_validation_claims_in_cli_output() -> None:
    """Check CLI help text and error messages."""
    # This is covered by the src check since CLI strings are in src/
    pass


def test_research_reports_do_not_claim_validation() -> None:
    """Scans research/reports/*.md (if any) and research/*.md for unnegated
    'validated'.

    This test is placed in the root tests/ directory so it can scan the
    research/ directory for unnegated validation claims.
    """
    research_root = pathlib.Path("research")
    if not research_root.exists():
        pytest.skip("research/ directory does not exist yet")

    # Scan research/*.md files
    md_files = list(research_root.rglob("*.md"))

    all_violations: list[str] = []
    for md_file in md_files:
        violations = _check_file(md_file)
        all_violations.extend(violations)

    # Also scan research/reports/*.md if the directory exists
    reports_dir = research_root / "reports"
    if reports_dir.exists():
        report_files = list(reports_dir.rglob("*.md"))
        for f in report_files:
            violations = _check_file(f)
            all_violations.extend(violations)

    assert not all_violations, "Found unnegated validation claims in research/:\n" + "\n".join(
        all_violations
    )


def test_research_protocol_explicitly_states_not_validation() -> None:
    """Read measurement_protocol.md, assert it contains a sentence stating
    the protocol is not a validation procedure until executed."""
    protocol_path = pathlib.Path("research/measurement_protocol.md")
    assert protocol_path.exists(), "research/measurement_protocol.md not found"

    with open(protocol_path, encoding="utf-8") as f:
        content = f.read()

    # The protocol must contain a sentence stating it is not a validation
    # procedure until executed
    # Look for a sentence like: "This protocol is not a validation procedure"
    # or "not a validation" in context
    lower = content.lower()

    # Check for key phrases that indicate the protocol is not validation
    has_not_validation = (
        "not a validation" in lower
        or "not constitute validation" in lower
        or "not represent validation" in lower
        or "not serve as validation" in lower
    )

    assert has_not_validation, (
        f"research/measurement_protocol.md must contain a sentence stating "
        f"the protocol is not a validation procedure until executed. "
        f"Found content (excerpt): {content[:200]!r}"
    )
