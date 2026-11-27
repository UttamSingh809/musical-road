from __future__ import annotations

SAFETY_BANNER = (
    "Theoretical proposal — not a construction specification. "
    "Requires professional civil, traffic, acoustics, and safety "
    "engineering review, authority approval, and controlled validation."
)


def get_safety_banner() -> str:
    """Return the canonical safety banner string."""
    return SAFETY_BANNER


def assert_banner_present(text: str) -> None:
    """Assert that the safety banner is present in the given text.

    Args:
        text: Text to check for the safety banner.

    Raises:
        AssertionError: If the safety banner is not found in the text.
    """
    if SAFETY_BANNER not in text:
        raise AssertionError("Safety banner not present in output")
