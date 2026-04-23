"""Configuration helpers for FocusGuard."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class AppConfig:
    """Runtime configuration values loaded from environment."""

    db_path: Path
    loop_seconds: int
    disable_password: str


# Load application configuration from environment variables.
def load_config() -> AppConfig:
    """Return validated runtime configuration."""
    db_path = Path(os.getenv("FOCUSGUARD_DB_PATH", "./focusguard.db")).resolve()
    loop_seconds = int(os.getenv("FOCUSGUARD_LOOP_SECONDS", "30"))
    disable_password = os.getenv("FOCUSGUARD_DISABLE_PASSWORD", "change-me")
    return AppConfig(
        db_path=db_path,
        loop_seconds=max(5, loop_seconds),
        disable_password=disable_password,
    )
