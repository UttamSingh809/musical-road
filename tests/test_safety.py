from __future__ import annotations

import pytest

from audio_musical_road.safety import (
    SAFETY_BANNER,
    assert_banner_present,
    get_safety_banner,
)


def test_safety_banner_is_canonical_string() -> None:
    """SAFETY_BANNER matches the exact required text."""
    expected = (
        "Theoretical proposal — not a construction specification. "
        "Requires professional civil, traffic, acoustics, and safety "
        "engineering review, authority approval, and controlled validation."
    )
    assert expected == SAFETY_BANNER


def test_get_safety_banner_returns_canonical() -> None:
    """get_safety_banner returns the canonical banner."""
    assert get_safety_banner() == SAFETY_BANNER


def test_assert_banner_present_raises_on_missing() -> None:
    """assert_banner_present raises AssertionError when banner absent."""
    with pytest.raises(AssertionError, match="Safety banner not present"):
        assert_banner_present("some text without the banner")


def test_assert_banner_present_passes_on_present() -> None:
    """assert_banner_present passes when banner is present."""
    text = f"Header\n{SAFETY_BANNER}\nFooter"
    assert_banner_present(text)  # Should not raise
