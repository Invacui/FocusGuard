"""View model for FocusGuard settings screen."""

from __future__ import annotations

from focusguard.db.repository import FocusRepository
from focusguard.security.secrets_store import decrypt_bytes, encrypt_bytes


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

    # AI Guard state operations
    def get_ai_guard_state(self) -> dict[str, object]:
        """Return current AI Guard state."""
        return self.repository.get_ai_guard_state()

    def set_ai_guard_state(
        self,
        enabled: bool,
        provider: str | None,
        model: str | None,
        api_key_plaintext: str | None,
        blocked_categories: list[str],
    ) -> None:
        """Persist AI Guard settings with encrypted key."""
        key_blob: bytes | None = None
        if api_key_plaintext:
            key_blob = encrypt_bytes(api_key_plaintext.encode("utf-8"))
        self.repository.set_ai_guard_state(
            enabled=enabled,
            provider=provider,
            model=model,
            api_key_encrypted=key_blob,
            blocked_categories=blocked_categories,
        )

    def get_ai_key_plaintext(self) -> str | None:
        """Return decrypted AI key from storage when available."""
        state = self.repository.get_ai_guard_state()
        blob = state.get("api_key_encrypted")
        if not blob:
            return None
        if isinstance(blob, bytes):
            return decrypt_bytes(blob).decode("utf-8", errors="ignore")
        return None

    # Import/export config
    def export_config_json(self) -> str:
        """Return JSON export of current configuration."""
        return self.repository.export_config_json()

    def import_config_json(self, text: str) -> None:
        """Import JSON config overwriting current rules."""
        self.repository.import_config_json(text)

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
