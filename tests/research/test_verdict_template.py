"""Tests for the validation verdict template (research/validation_verdict_template.md)."""

from __future__ import annotations


def test_template_verdict_field_is_enum() -> None:
    """The template's verdict field is one of the three permitted words."""
    template_path = "research/validation_verdict_template.md"
    with open(template_path, encoding="utf-8") as f:
        content = f.read()

    # The verdict field should only allow "consistent", "inconsistent",
    # or "inconclusive"
    permitted = ['"consistent"', '"inconsistent"', '"inconclusive"']
    for p in permitted:
        assert p in content, f"Expected permitted verdict '{p}' in template"

    # Check that the template enforces the enum via its text
    # The verdict field description says "One of exactly three words"
    assert "One of exactly three words" in content


def test_template_non_validation_paragraph_is_present() -> None:
    """The template has the 'What the verdict does NOT mean' paragraph."""
    template_path = "research/validation_verdict_template.md"
    with open(template_path, encoding="utf-8") as f:
        content = f.read()

    # The non-editable paragraph about what the verdict does not mean
    assert "This study compared model predictions to physical measurements" in content
    assert "does not certify any road" in content
    assert "See SECURITY.md §1" in content


def test_template_requires_two_signatures() -> None:
    """The template requires both researcher and independent reviewer signatures."""
    template_path = "research/validation_verdict_template.md"
    with open(template_path, encoding="utf-8") as f:
        content = f.read()

    assert "Researcher signature" in content
    assert "Independent Reviewer signature" in content
    assert "qualified engineer or acoustician" in content
