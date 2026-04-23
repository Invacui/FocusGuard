"""View model for FocusGuard settings screen."""

from __future__ import annotations

from focusguard.db.repository import FocusRepository


class SettingsViewModel:
    """Exposes repository-backed operations to the UI."""

    # Construct view model with repository dependency.
    def __init__(self, repository: FocusRepository) -> None:
        """Initialize settings view model."""
        self.repository = repository

    # Read active app list as display text.
    def get_apps_text(self) -> str:
        """Return blocked apps as newline-separated text."""
        return "\n".join(self.repository.get_active_apps())

    # Read active site list as display text.
    def get_sites_text(self) -> str:
        """Return blocked sites as newline-separated text."""
        return "\n".join(self.repository.get_active_sites())

    # Read schedules as editable text rows.
    def get_schedule_text(self) -> str:
        """Return schedules as one tuple per line."""
        rows = self.repository.get_schedules()
        return "\n".join(f"{d},{s},{e}" for d, s, e in rows)

    # Read active block schedule rules from scheduler table.
    def get_block_schedule_rules(self) -> list[dict[str, str | None]]:
        """Return all active block scheduler rules."""
        return self.repository.get_block_schedules()

    # Read active keywords as display text.
    def get_keywords_text(self) -> str:
        """Return blocked keywords as newline-separated text."""
        return "\n".join(self.repository.get_active_keywords())

    # Persist apps from multiline input.
    def save_apps_text(self, value: str) -> None:
        """Save blocked apps from text input."""
        apps = [x.strip() for x in value.splitlines() if x.strip()]
        self.repository.set_apps(apps)

    # Persist sites from multiline input.
    def save_sites_text(self, value: str) -> None:
        """Save blocked sites from text input."""
        sites = [x.strip() for x in value.splitlines() if x.strip()]
        self.repository.set_sites(sites)

    # Persist schedules from CSV-like multiline input.
    def save_schedule_text(self, value: str) -> None:
        """Save schedules from day,start,end text rows."""
        schedules: list[tuple[int, str, str]] = []
        for line in value.splitlines():
            line = line.strip()
            if not line:
                continue
            day_s, start, end = [x.strip() for x in line.split(",")]
            schedules.append((int(day_s), start, end))
        self.repository.set_schedules(schedules)

    # Persist scheduler rules from typed payload list.
    def save_block_schedule_rules(self, rules: list[dict[str, str | None]]) -> None:
        """Save scheduler rules from UI-created payloads."""
        self.repository.set_block_schedules(rules)

    # Return whether a user account exists.
    def has_user(self) -> bool:
        """Return True when a FocusGuard login user exists."""
        return self.repository.has_user()

    # Create initial user.
    def create_user(self, username: str, password: str) -> None:
        """Create a user account for login gate."""
        self.repository.create_user(username, password)

    # Verify credentials.
    def verify_user(self, username: str, password: str) -> bool:
        """Return True when credentials are correct."""
        return self.repository.verify_user(username, password)

    # Change password for account settings.
    def change_password(self, username: str, new_password: str) -> None:
        """Update password for the given username."""
        self.repository.change_password(username, new_password)

    # PAT operations
    def set_pat(self, pat_value: str) -> None:
        """Persist PAT hash for the current service session."""
        self.repository.set_pat(pat_value)

    def has_pat(self) -> bool:
        """Return True when a PAT hash is currently set."""
        return self.repository.get_pat_hash() is not None

    def verify_pat(self, pat_value: str) -> bool:
        """Return True when PAT is valid."""
        return self.repository.verify_pat(pat_value)

    def clear_pat(self) -> None:
        """Clear PAT state."""
        self.repository.clear_pat()

    # Persist keywords from multiline input.
    def save_keywords_text(self, value: str) -> None:
        """Save blocked keywords from text input."""
        keywords = [x.strip() for x in value.splitlines() if x.strip()]
        self.repository.set_keywords(keywords)

    # Return latest logs for user visibility.
    def get_logs_text(self) -> str:
        """Return recent logs as display text."""
        logs = self.repository.latest_logs(100)
        return "\n".join(f"{ts} | {event}" for event, ts in logs)
