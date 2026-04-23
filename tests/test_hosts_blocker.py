"""Tests for hosts block composition."""

from focusguard.blocking.hosts_blocker import MARKER_END, MARKER_START, merge_managed_block


# Ensure managed block is inserted when missing.
def test_merge_managed_block_inserts_markers() -> None:
    """Merged content must include FocusGuard marker section."""
    merged = merge_managed_block("127.0.0.1 localhost\n", ["9gag.com"])
    assert MARKER_START in merged
    assert MARKER_END in merged
    assert "127.0.0.1 9gag.com" in merged


# Ensure managed block replacement is idempotent.
def test_merge_managed_block_replaces_existing() -> None:
    """Second merge should replace old managed block only once."""
    initial = "127.0.0.1 localhost\n# focusguard-start\n127.0.0.1 old.com\n# focusguard-end\n"
    merged = merge_managed_block(initial, ["new.com"])
    assert "old.com" not in merged
    assert merged.count("# focusguard-start") == 1
