"""SQLite repository for FocusGuard data."""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Iterable

from focusguard.security.auth import hash_pat, hash_password, new_salt, verify_password
import json


def _csv_join(items: Iterable[str]) -> str:
    """Join string items into stable CSV representation."""
    return ",".join(sorted({x.strip() for x in items if x.strip()}))


def _csv_split(value: str | None) -> list[str]:
    """Split CSV string into list of strings."""
    if not value:
        return []
    return [x.strip() for x in value.split(",") if x.strip()]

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
            # Lightweight migrations for existing DBs created with older schema.sql.
            self._migrate(conn)
            conn.commit()

    def _migrate(self, conn: sqlite3.Connection) -> None:
        """Apply best-effort schema migrations."""
        cols = {str(r[1]) for r in conn.execute("PRAGMA table_info(ai_guard_state)").fetchall()}
        if "model" not in cols:
            conn.execute("ALTER TABLE ai_guard_state ADD COLUMN model TEXT")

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
            conn.execute("DELETE FROM ai_guard_state")
            conn.execute("DELETE FROM process_history")
            conn.commit()

    # Read AI Guard config state.
    def get_ai_guard_state(self) -> dict[str, object]:
        """Return AI Guard state including encrypted key blob."""
        with sqlite3.connect(self.db_path) as conn:
            row = conn.execute(
                """
                SELECT enabled, provider, model, api_key_encrypted, blocked_categories_csv, last_ai_run_ts
                FROM ai_guard_state
                WHERE id = 1
                """
            ).fetchone()
        if not row:
            return {
                "enabled": False,
                "provider": None,
                "model": None,
                "api_key_encrypted": None,
                "blocked_categories": [],
                "last_ai_run_ts": None,
            }
        enabled, provider, model, key_blob, cats_csv, last_ts = row
        return {
            "enabled": bool(int(enabled or 0)),
            "provider": str(provider) if provider is not None else None,
            "model": str(model) if model is not None else None,
            "api_key_encrypted": key_blob,
            "blocked_categories": _csv_split(str(cats_csv) if cats_csv is not None else None),
            "last_ai_run_ts": str(last_ts) if last_ts is not None else None,
        }

    # Persist AI Guard config state.
    def set_ai_guard_state(
        self,
        enabled: bool,
        provider: str | None,
        model: str | None,
        api_key_encrypted: bytes | None,
        blocked_categories: list[str] | None = None,
    ) -> None:
        """Upsert AI Guard state values."""
        cats_csv = _csv_join(blocked_categories or [])
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """
                INSERT INTO ai_guard_state(id, enabled, provider, model, api_key_encrypted, blocked_categories_csv, last_ai_run_ts)
                VALUES (1, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
                ON CONFLICT(id) DO UPDATE SET
                  enabled = excluded.enabled,
                  provider = excluded.provider,
                  model = excluded.model,
                  api_key_encrypted = excluded.api_key_encrypted,
                  blocked_categories_csv = excluded.blocked_categories_csv,
                  last_ai_run_ts = CURRENT_TIMESTAMP
                """,
                (1 if enabled else 0, provider, model, api_key_encrypted, cats_csv),
            )
            conn.commit()

    # Append one process snapshot entry.
    def append_process_history(self, process_name: str, pid: int | None = None) -> None:
        """Insert one process history row."""
        name = process_name.strip()
        if not name:
            return
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                "INSERT INTO process_history(process_name, pid) VALUES (?, ?)",
                (name, pid),
            )
            conn.commit()

    # Read latest process history.
    def latest_process_history(self, limit: int = 200) -> list[tuple[str, str, int | None]]:
        """Return recent process history as (timestamp, name, pid)."""
        with sqlite3.connect(self.db_path) as conn:
            rows = conn.execute(
                "SELECT timestamp, process_name, pid FROM process_history ORDER BY id DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [(str(r[0]), str(r[1]), int(r[2]) if r[2] is not None else None) for r in rows]

    def processes_seen_last_hours(self, hours: int = 24, limit: int = 500) -> list[str]:
        """Return distinct process names seen in last N hours."""
        hrs = max(1, int(hours))
        lim = max(1, int(limit))
        with sqlite3.connect(self.db_path) as conn:
            rows = conn.execute(
                """
                SELECT DISTINCT process_name
                FROM process_history
                WHERE timestamp >= datetime('now', ?)
                ORDER BY process_name COLLATE NOCASE ASC
                LIMIT ?
                """,
                (f"-{hrs} hours", lim),
            ).fetchall()
        return [str(r[0]) for r in rows if r and r[0] is not None]

    # Export full configuration as JSON-compatible dict (excludes AI key).
    def export_config(self) -> dict[str, object]:
        """Return exportable config including AI categories and provider, excluding secrets."""
        ai = self.get_ai_guard_state()
        ai_export = {
            "enabled": bool(ai.get("enabled")),
            "provider": ai.get("provider"),
            "model": ai.get("model"),
            "blocked_categories": ai.get("blocked_categories") or [],
        }
        return {
            "apps": self.get_active_apps(),
            "sites": self.get_active_sites(),
            "keywords": self.get_active_keywords(),
            "block_schedules": self.get_block_schedules(),
            "ai_guard": ai_export,
        }

    # Import configuration from JSON-compatible dict.
    def import_config(self, payload: dict[str, object]) -> None:
        """Import config and overwrite current rules/schedules (keeps users, excludes keys)."""
        apps = payload.get("apps") if isinstance(payload.get("apps"), list) else []
        sites = payload.get("sites") if isinstance(payload.get("sites"), list) else []
        keywords = payload.get("keywords") if isinstance(payload.get("keywords"), list) else []
        block_schedules = payload.get("block_schedules") if isinstance(payload.get("block_schedules"), list) else []
        ai_guard = payload.get("ai_guard") if isinstance(payload.get("ai_guard"), dict) else {}

        self.set_apps([str(x) for x in apps if isinstance(x, str)])
        self.set_sites([str(x) for x in sites if isinstance(x, str)])
        self.set_keywords([str(x) for x in keywords if isinstance(x, str)])

        rules: list[dict[str, str | None]] = []
        for r in block_schedules:
            if not isinstance(r, dict):
                continue
            rules.append(
                {
                    "rule_type": str(r.get("rule_type") or ""),
                    "days_csv": str(r.get("days_csv")) if r.get("days_csv") is not None else None,
                    "start_time": str(r.get("start_time")) if r.get("start_time") is not None else None,
                    "end_time": str(r.get("end_time")) if r.get("end_time") is not None else None,
                    "start_datetime": str(r.get("start_datetime")) if r.get("start_datetime") is not None else None,
                    "end_datetime": str(r.get("end_datetime")) if r.get("end_datetime") is not None else None,
                }
            )
        self.set_block_schedules(rules)

        enabled = bool(ai_guard.get("enabled")) if isinstance(ai_guard, dict) else False
        provider = str(ai_guard.get("provider")) if isinstance(ai_guard.get("provider"), str) else None
        model = str(ai_guard.get("model")) if isinstance(ai_guard.get("model"), str) else None
        cats = ai_guard.get("blocked_categories") if isinstance(ai_guard.get("blocked_categories"), list) else []
        cats_list = [str(x) for x in cats if isinstance(x, str)]
        # key excluded by design
        self.set_ai_guard_state(enabled=enabled, provider=provider, model=model, api_key_encrypted=None, blocked_categories=cats_list)

    # Serialize config to JSON string.
    def export_config_json(self) -> str:
        """Return JSON string export of config."""
        return json.dumps(self.export_config(), indent=2, ensure_ascii=False)

    # Load config from JSON string.
    def import_config_json(self, text: str) -> None:
        """Parse JSON and import config."""
        payload = json.loads(text)
        if not isinstance(payload, dict):
            raise ValueError("Invalid config JSON payload.")
        self.import_config(payload)
