"""Audit logging abstraction."""

from __future__ import annotations

from focusguard.db.repository import FocusRepository


class AuditLogger:
    """Structured logger backed by repository logs table."""

    # Initialize logger with repository dependency.
    def __init__(self, repository: FocusRepository) -> None:
        """Construct audit logger."""
        self.repository = repository

    # Write generic event entry.
    def info(self, message: str) -> None:
        """Persist informational event."""
        self.repository.log_event(f"INFO: {message}")

    # Write warning event entry.
    def warning(self, message: str) -> None:
        """Persist warning event."""
        self.repository.log_event(f"WARN: {message}")

    # Write error event entry.
    def error(self, message: str) -> None:
        """Persist error event."""
        self.repository.log_event(f"ERROR: {message}")
