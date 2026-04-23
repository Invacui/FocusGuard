"""Tests for schedule window checks."""

from datetime import datetime

from focusguard.scheduling.window_checker import is_in_allowed_window


# Verify true when current time is inside configured window.
def test_is_in_allowed_window_true() -> None:
    """Should allow inside configured schedule."""
    now = datetime(2026, 4, 20, 20, 30)  # Monday
    schedules = [(0, "20:00", "21:00")]
    assert is_in_allowed_window(schedules, now=now) is True


# Verify false when current time is outside configured window.
def test_is_in_allowed_window_false() -> None:
    """Should block outside configured schedule."""
    now = datetime(2026, 4, 20, 22, 30)  # Monday
    schedules = [(0, "20:00", "21:00")]
    assert is_in_allowed_window(schedules, now=now) is False
