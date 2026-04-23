"""SQLite repository for FocusGuard data."""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Iterable

from focusguard.security.auth import hash_pat, hash_password, new_salt, verify_password

class FocusRepository:
    """Repository abstraction over FocusGuard SQLite database."""

    # Initialize repository and ensure schema exists.
    def __init__(self, db_path: Path, schema_path: Path) -> None:
        """Create a repository instance for the provided database path."""
        self.db_path = db_path
        self.schema_path = schema_path
        self._init_db()

    # Create tables if they are missing.
    def _init_db(self) -> None:
        """Initialize database schema from SQL file."""
        sql = self.schema_path.read_text(encoding="utf-8")
        with sqlite3.connect(self.db_path) as conn:
            conn.executescript(sql)
            conn.commit()

    # Return active blocked process names.
    def get_active_apps(self) -> list[str]:
        """Fetch active blocked app process names."""
        with sqlite3.connect(self.db_path) as conn:
            rows = conn.execute(
                "SELECT process_name FROM blocked_apps WHERE is_active = 1"
            ).fetchall()
        return [r[0] for r in rows]

    # Return active blocked domain names.
    def get_active_sites(self) -> list[str]:
        """Fetch active blocked website domains."""
        with sqlite3.connect(self.db_path) as conn:
            rows = conn.execute("SELECT domain FROM blocked_sites WHERE is_active = 1").fetchall()
        return [r[0] for r in rows]

    # Return active blocked keywords.
    def get_active_keywords(self) -> list[str]:
        """Fetch active blocked content keywords."""
        with sqlite3.connect(self.db_path) as conn:
            rows = conn.execute(
                "SELECT keyword FROM blocked_keywords WHERE is_active = 1"
            ).fetchall()
        return [r[0] for r in rows]

    # Return configured schedule tuples.
    def get_schedules(self) -> list[tuple[int, str, str]]:
        """Fetch schedule rows as day, start, end."""
        with sqlite3.connect(self.db_path) as conn:
            rows = conn.execute(
                "SELECT day_of_week, start_time, end_time FROM schedules"
            ).fetchall()
        return [(int(r[0]), str(r[1]), str(r[2])) for r in rows]

    # Return active block schedule rules for scheduler modes.
    def get_block_schedules(self) -> list[dict[str, str | None]]:
        """Fetch active block schedule rules used by scheduler UI."""
        with sqlite3.connect(self.db_path) as conn:
            rows = conn.execute(
                """
                SELECT rule_type, days_csv, start_time, end_time, start_datetime, end_datetime
                FROM block_schedules
                WHERE is_active = 1
                ORDER BY id ASC
                """
            ).fetchall()
        return [
            {
                "rule_type": str(r[0]),
                "days_csv": str(r[1]) if r[1] is not None else None,
                "start_time": str(r[2]) if r[2] is not None else None,
                "end_time": str(r[3]) if r[3] is not None else None,
                "start_datetime": str(r[4]) if r[4] is not None else None,
                "end_datetime": str(r[5]) if r[5] is not None else None,
            }
            for r in rows
        ]

    # Append event to audit logs.
    def log_event(self, event: str) -> None:
        """Insert a new event into the logs table."""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("INSERT INTO logs(event) VALUES (?)", (event,))
            conn.commit()

    # Read latest log events for UI and troubleshooting.
    def latest_logs(self, limit: int = 50) -> list[tuple[str, str]]:
        """Return recent logs as event and timestamp."""
        with sqlite3.connect(self.db_path) as conn:
            rows = conn.execute(
                "SELECT event, timestamp FROM logs ORDER BY id DESC LIMIT ?", (limit,)
            ).fetchall()
        return [(str(r[0]), str(r[1])) for r in rows]

    # Upsert app process names as active entries.
    def set_apps(self, process_names: Iterable[str]) -> None:
        """Replace active blocked apps with provided process names."""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("UPDATE blocked_apps SET is_active = 0")
            for name in process_names:
                conn.execute(
                    """
                    INSERT INTO blocked_apps(process_name, is_active)
                    VALUES (?, 1)
                    ON CONFLICT(process_name) DO UPDATE SET is_active = 1
                    """,
                    (name.strip(),),
                )
            conn.commit()

    # Upsert blocked sites as active entries.
    def set_sites(self, domains: Iterable[str]) -> None:
        """Replace active blocked sites with provided domains."""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("UPDATE blocked_sites SET is_active = 0")
            for domain in domains:
                conn.execute(
                    """
                    INSERT INTO blocked_sites(domain, is_active)
                    VALUES (?, 1)
                    ON CONFLICT(domain) DO UPDATE SET is_active = 1
                    """,
                    (domain.strip(),),
                )
            conn.commit()

    # Upsert blocked keywords as active entries.
    def set_keywords(self, keywords: Iterable[str]) -> None:
        """Replace active blocked keywords with provided values."""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("UPDATE blocked_keywords SET is_active = 0")
            for keyword in keywords:
                conn.execute(
                    """
                    INSERT INTO blocked_keywords(keyword, is_active)
                    VALUES (?, 1)
                    ON CONFLICT(keyword) DO UPDATE SET is_active = 1
                    """,
                    (keyword.strip(),),
                )
            conn.commit()

    # Replace full schedule with new values.
    def set_schedules(self, schedules: Iterable[tuple[int, str, str]]) -> None:
        """Replace schedules with provided day/start/end tuples."""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("DELETE FROM schedules")
            for day, start, end in schedules:
                conn.execute(
                    "INSERT INTO schedules(day_of_week, start_time, end_time) VALUES (?, ?, ?)",
                    (day, start, end),
                )
            conn.commit()

    # Replace active block schedule rules from scheduler UI.
    def set_block_schedules(self, rules: Iterable[dict[str, str | None]]) -> None:
        """Replace block scheduler rules with provided rule payloads."""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("UPDATE block_schedules SET is_active = 0")
            for rule in rules:
                conn.execute(
                    """
                    INSERT INTO block_schedules(
                        rule_type, days_csv, start_time, end_time, start_datetime, end_datetime, is_active
                    ) VALUES (?, ?, ?, ?, ?, ?, 1)
                    """,
                    (
                        rule.get("rule_type"),
                        rule.get("days_csv"),
                        rule.get("start_time"),
                        rule.get("end_time"),
                        rule.get("start_datetime"),
                        rule.get("end_datetime"),
                    ),
                )
            conn.commit()

    # Check whether a local user account exists.
    def has_user(self) -> bool:
        """Return True if at least one user is configured."""
        with sqlite3.connect(self.db_path) as conn:
            row = conn.execute("SELECT COUNT(1) FROM users").fetchone()
        return bool(row and int(row[0]) > 0)

    # Create initial user credentials.
    def create_user(self, username: str, password: str) -> None:
        """Create a new user account."""
        salt = new_salt()
        pw_hash = hash_password(password=password, salt=salt)
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                "INSERT INTO users(username, password_salt, password_hash) VALUES (?, ?, ?)",
                (username.strip(), salt, pw_hash),
            )
            conn.commit()

    # Verify user credentials.
    def verify_user(self, username: str, password: str) -> bool:
        """Return True when username/password is valid."""
        with sqlite3.connect(self.db_path) as conn:
            row = conn.execute(
                "SELECT password_salt, password_hash FROM users WHERE username = ?",
                (username.strip(),),
            ).fetchone()
        if not row:
            return False
        salt, pw_hash = row[0], row[1]
        return verify_password(password=password, salt=salt, expected_hash=pw_hash)

    # Change password for an existing user.
    def change_password(self, username: str, new_password: str) -> None:
        """Update password for the given username."""
        salt = new_salt()
        pw_hash = hash_password(password=new_password, salt=salt)
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                "UPDATE users SET password_salt = ?, password_hash = ? WHERE username = ?",
                (salt, pw_hash, username.strip()),
            )
            conn.commit()

    # Store PAT hash for current running service session.
    def set_pat(self, pat_value: str) -> None:
        """Store hashed PAT token in app state."""
        pat_h = hash_pat(pat_value)
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                "INSERT INTO app_state(key, value) VALUES ('pat_hash', ?) "
                "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
                (pat_h,),
            )
            conn.commit()

    # Return stored PAT hash or None.
    def get_pat_hash(self) -> str | None:
        """Return hashed PAT token when set."""
        with sqlite3.connect(self.db_path) as conn:
            row = conn.execute("SELECT value FROM app_state WHERE key = 'pat_hash'").fetchone()
        return str(row[0]) if row and row[0] is not None else None

    # Clear stored PAT state.
    def clear_pat(self) -> None:
        """Remove PAT hash from app state."""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("DELETE FROM app_state WHERE key = 'pat_hash'")
            conn.commit()

    # Verify PAT token matches stored hash.
    def verify_pat(self, pat_value: str) -> bool:
        """Return True when provided PAT matches stored PAT hash."""
        expected = self.get_pat_hash()
        if not expected:
            return False
        return hash_pat(pat_value) == expected

    # Delete all persisted user/config state from DB.
    def wipe_all(self) -> None:
        """Delete all persisted FocusGuard data from database."""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("DELETE FROM blocked_apps")
            conn.execute("DELETE FROM blocked_sites")
            conn.execute("DELETE FROM blocked_keywords")
            conn.execute("DELETE FROM schedules")
            conn.execute("DELETE FROM block_schedules")
            conn.execute("DELETE FROM logs")
            conn.execute("DELETE FROM users")
            conn.execute("DELETE FROM app_state")
            conn.commit()
